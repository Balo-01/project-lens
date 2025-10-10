# scripts/langgraph/rag_agent.py
from typing import Annotated, List, Dict, Any, Callable, Tuple
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig

from utils.prompt_utils import RAG_EXTRA_INSTRUCTIONS
from utils.prompt_builder import build_prompt
from utils.chat_utils import process_question
from utils.logging_setup import get_loggers
from config.config import LoggerConfig

logger_info, logger_error = get_loggers(LoggerConfig())


# ---------- Adapters (dict <-> BaseMessage) ----------
def dict_to_msg(d: Dict[str, Any]) -> BaseMessage:
    role = d.get("role")
    content = d.get("content", "")
    if role == "user":
        from langchain_core.messages import HumanMessage

        return HumanMessage(content=content)
    else:
        from langchain_core.messages import AIMessage

        return AIMessage(content=content)


def msg_to_dict(m: BaseMessage) -> Dict[str, str]:
    role = "assistant" if m.type == "ai" else "user" if m.type == "human" else m.type
    return {"role": role, "content": m.content}


# ---------- Agent State ----------
class State(TypedDict, total=False):
    # Conversation memory
    messages: Annotated[List[BaseMessage], add_messages]
    # Retrieval context (text chunks)
    context: List[str]
    # Routing decisions
    mode: str  # "Basic" or "RAG"
    can_answer: bool  # set by route / retrieve
    last_user_text: str  # convenience
    # Debug
    reason: str


graph = StateGraph(State)


# ---------- Route node ----------
def route(state: State, config: RunnableConfig):
    cfg = (config or {}).get("configurable", {})
    mode = cfg.get("mode") or "Basic"
    state["mode"] = mode

    # Last user turn (if any)
    last_human = next(
        (m for m in reversed(state["messages"]) if isinstance(m, HumanMessage)), None
    )
    user_text = last_human.content if last_human else ""
    state["last_user_text"] = user_text

    logger_info.info("route: mode=%s user_text_len=%d", mode, len(user_text))

    if not user_text.strip():
        # Nothing to answer; go straight to fallback
        state["can_answer"] = False
        state["reason"] = "empty_query"
        return {"messages": [AIMessage(content="Could you share your question?")]}

    # Decide next hop
    if mode == "RAG":
        # let retrieve node decide based on hits
        return {}  # fall through to edge route
    else:
        # Basic mode: we can answer without retrieval
        state["can_answer"] = True
        state["reason"] = "basic_mode"
        return {}


graph.add_node("route", route)


# ---------- Retrieve node ----------
def retrieve(state: State, config: RunnableConfig):
    """
    Calls a retriever passed via config.configurable["retriever"].
    Expected signature: retriever(query: str, top_k: int) -> List[str]
    """
    cfg = (config or {}).get("configurable", {})
    retriever: Callable[[str, int], List[str]] = cfg.get("retriever")
    top_k = int(cfg.get("top_k") or 6)

    user_text = state.get("last_user_text", "")

    chunks: List[str] = []
    if callable(retriever):
        try:
            # Your app already does ensemble retrieval; we just want plain text chunks
            chunks = retriever(user_text, top_k)
        except Exception as e:
            logger_error.error("retrieve: retriever failed: %s", e, exc_info=True)

    state["context"] = chunks
    state["can_answer"] = bool(chunks)  # if no context, we likely fall back
    state["reason"] = "rag_ok" if chunks else "no_context"

    logger_info.info("retrieve: got %d chunks", len(chunks))

    return {}


graph.add_node("retrieve", retrieve)


# ---------- Respond node ----------
def respond(state: State, config: RunnableConfig):
    """
    Builds a RAG prompt (or basic prompt) and uses process_question to answer.
    Expects config.configurable to carry:
      - models
      - system_prompt
      - mode ("RAG" or "Basic")
    """
    cfg = (config or {}).get("configurable", {})
    models = cfg.get("models")
    system_prompt: str = cfg.get("system_prompt") or ""
    mode = state.get("mode", "Basic")

    # Grab history in dict form for process_question
    dict_messages = [msg_to_dict(m) for m in state["messages"]]

    # Build final prompt
    if mode == "RAG":
        rag_sys = (system_prompt or "") + "\n\n" + RAG_EXTRA_INSTRUCTIONS
        only_text_chunks = state.get("context", []) or []
        prompt_to_answer = build_prompt(
            only_text_chunks,
            state.get("last_user_text", ""),
            rag_sys,
        )
    else:
        # Basic mode: just system prompt
        prompt_to_answer = system_prompt

    logger_info.info("respond: mode=%s, chunks=%d", mode, len(state.get("context", [])))

    reply = process_question(
        state.get("last_user_text", ""),
        models,
        prompt_to_answer,
        dict_messages,
    )

    if not isinstance(reply, AIMessage):
        reply = AIMessage(content=str(reply))

    return {"messages": [reply]}


graph.add_node("respond", respond)


# ---------- Fallback node ----------
def fallback(state: State, config: RunnableConfig):
    fallback_text = (
        "I don't have the information to answer that directly. "
        "If you can share more details or a policy reference, I can try again. "
        "Otherwise I can connect you with a human colleague."
    )
    return {"messages": [AIMessage(content=f"[fallback] {fallback_text}")]}


graph.add_node("fallback", fallback)


# ---------- Edges ----------
graph.add_edge(START, "route")


# From route, go to retrieve if RAG; otherwise directly to respond
def after_route(state: State) -> str:
    mode = state.get("mode", "Basic")
    return "retrieve" if mode == "RAG" else "respond"


graph.add_conditional_edges(
    "route", after_route, path_map={"retrieve": "retrieve", "respond": "respond"}
)


# After retrieve, decide respond vs fallback
def after_retrieve(state: State) -> str:
    return "respond" if state.get("can_answer") else "fallback"


graph.add_conditional_edges(
    "retrieve", after_retrieve, path_map={"respond": "respond", "fallback": "fallback"}
)

graph.add_edge("respond", END)
graph.add_edge("fallback", END)

_compiled = graph.compile()


# ---------- Public entrypoint ----------
def run_chat_turn(
    messages_dict: List[Dict[str, str]],
    *,
    models=None,
    system_prompt: str | None = None,
    mode: str = "Basic",
    retriever: Callable[[str, int], List[str]] | None = None,
    top_k: int = 6,
) -> Tuple[List[Dict[str, str]], str, List[str]]:
    """
    Run one chat turn through the RAG agent.
    Returns: (updated_messages_as_dicts, last_ai_text, used_context_chunks)
    """
    lg_messages = [dict_to_msg(m) for m in messages_dict]

    cfg: RunnableConfig = {
        "configurable": {
            "models": models,
            "system_prompt": system_prompt,
            "mode": mode,
            "retriever": retriever,
            "top_k": top_k,
        }
    }

    result_state = _compiled.invoke({"messages": lg_messages}, cfg)
    out_msgs = [msg_to_dict(m) for m in result_state["messages"]]

    last_ai = next(
        (m for m in reversed(result_state["messages"]) if isinstance(m, AIMessage)),
        None,
    )
    last_ai_text = last_ai.content if last_ai else ""
    used_ctx = result_state.get("context", [])

    return out_msgs, last_ai_text, used_ctx
