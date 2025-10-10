# scripts/langgraph/rag_agent.py
from typing import Annotated, List, Dict, Any, Callable, Tuple
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig

from utils.prompt_utils import RAG_EXTRA_INSTRUCTIONS
from utils.prompt_builder import build_prompt
from utils.chat_utils import (
    process_question,
    answer_question,
)  # answer_question for persona-check helper
from utils.guardrails_utils import guardrails_check_input, guardrails_check_output
from utils.persona_change_checker import check_persona_change
from utils.logging_setup import get_loggers
from config.config import LoggerConfig, ModelConfig

logger_info, logger_error = get_loggers(LoggerConfig())


# ---------- Adapters ----------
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
    messages: Annotated[List[BaseMessage], add_messages]
    context: List[str]
    extra_policy_context: str
    mode: str
    can_answer: bool
    last_user_text: str
    reason: str
    blocked_input: bool
    sanitized_question: str
    should_show_refs: bool


graph = StateGraph(State)


# ---------- Nodes ----------
def get_last_user(state: State) -> str:
    last_human = next(
        (m for m in reversed(state["messages"]) if isinstance(m, HumanMessage)), None
    )
    return last_human.content if last_human else ""


def route(state: State, config: RunnableConfig):
    cfg = (config or {}).get("configurable", {})
    state["mode"] = cfg.get("mode") or "Basic"
    state["last_user_text"] = get_last_user(state)
    state["should_show_refs"] = False
    if not state["last_user_text"].strip():
        return {"messages": [AIMessage(content="Could you share your question?")]}
    return {}


graph.add_node("route", route)


def input_guard(state: State, config: RunnableConfig):
    """Replicates your guardrails_check_input block, including model routing."""
    cfg = (config or {}).get("configurable", {})
    models = cfg.get("models")
    system_prompt = cfg.get("system_prompt") or ""
    question = state.get("last_user_text", "")

    # last_user_text doesn't exist

    # Choose the redirector function exactly like your commented code
    if getattr(ModelConfig, "OPTION", "VANILLA") == "VANILLA":
        from utils.chat_utils import _attempt_input_redirect_openai as redirect_fn
    else:
        from utils.chat_utils import _attempt_input_redirect_langchain as redirect_fn

    blocked, sanitized = guardrails_check_input(
        question,
        logger_info,
        lambda: redirect_fn(
            models.get("basic") if models else None,
            system_prompt,
            question,
            logger_info,
        ),
        ModelConfig,
    )

    state["blocked_input"] = bool(blocked)
    state["sanitized_question"] = sanitized if sanitized is not None else question
    if blocked:
        return {"messages": [AIMessage(content=sanitized)]}
    return {}


graph.add_node("input_guard", input_guard)


def persona_switch(state: State, config: RunnableConfig):
    """If user asked to change persona, your existing flow will handle message + UI, so we just check."""
    cfg = (config or {}).get("configurable", {})
    models = cfg.get("models")
    msg_dicts = [msg_to_dict(m) for m in state["messages"]]
    decision = check_persona_change(
        model=models.get("low_temp") if models else None,
        user_text=state.get("last_user_text", ""),
        messages=msg_dicts,
        answer_function=answer_question,
    )
    # We don’t mutate persona here (UI/streamlit handles it); node left for parity & logging.
    logger_info.info("persona_switch: %s", str(decision))
    return {}


graph.add_node("persona_switch", persona_switch)


def retrieve(state: State, config: RunnableConfig):
    cfg = (config or {}).get("configurable", {})
    retriever: Callable[[str, int], List[str]] = cfg.get("retriever")
    top_k = int(cfg.get("top_k") or 6)

    chunks: List[str] = []
    if state.get("mode") == "RAG" and callable(retriever):
        try:
            chunks = retriever(
                state.get("sanitized_question") or state.get("last_user_text", ""),
                top_k,
            )
        except Exception as e:
            logger_error.error("retrieve failed: %s", e, exc_info=True)

    state["context"] = chunks
    state["can_answer"] = bool(chunks)
    state["reason"] = "rag_ok" if chunks else "no_context"
    logger_info.info("retrieve: %d chunks", len(chunks))
    return {}


graph.add_node("retrieve", retrieve)


def extra_policy(state: State, config: RunnableConfig):
    """Load additional policy text (if any) and attach it. Mirrors your load_policies_for_prompt()."""
    cfg = (config or {}).get("configurable", {})
    loader: Callable[[], str] = cfg.get("load_policies_for_prompt")
    extra = ""
    if callable(loader):
        try:
            extra = loader() or ""
        except Exception as e:
            logger_error.error("extra_policy failed: %s", e, exc_info=True)
    state["extra_policy_context"] = extra
    return {}


graph.add_node("extra_policy", extra_policy)


def respond(state: State, config: RunnableConfig):
    cfg = (config or {}).get("configurable", {})
    models = cfg.get("models")
    system_prompt: str = cfg.get("system_prompt") or ""
    mode = cfg.get("mode", "Basic")

    # messages for LLM call
    dict_messages = [msg_to_dict(m) for m in state["messages"]]

    if mode == "RAG":
        rag_sys = (system_prompt or "") + "\n\n" + RAG_EXTRA_INSTRUCTIONS
        chunks = state.get("context", []) or []
        extra = state.get("extra_policy_context", "")
        only_text_chunks = list(chunks)
        if extra:
            only_text_chunks.append(extra)
        prompt_to_answer = build_prompt(
            only_text_chunks,
            state.get("sanitized_question") or state.get("last_user_text", ""),
            rag_sys,
        )
    else:
        prompt_to_answer = (system_prompt or "") + (
            state.get("extra_policy_context", "") or ""
        )

    reply = process_question(
        state.get("sanitized_question") or state.get("last_user_text", ""),
        models,
        prompt_to_answer,
        dict_messages,
    )
    if not isinstance(reply, AIMessage):
        reply = AIMessage(content=str(reply))

    # Mark whether references should be shown (only if RAG and no explicit fallbacky phrasing)
    low = reply.content.lower()
    fallback_phrases = [
        "[fallback]",
        "i'm sorry",
        "i can only assist",
        "only answer",
        "not related to insurance",
        "cannot answer",
        "outside insurance",
        "not fully certain",
        "please escalate this to human review",
    ]
    state["should_show_refs"] = (
        (mode == "RAG")
        and bool(state.get("context"))
        and not any(x in low for x in fallback_phrases)
    )

    return {"messages": [reply]}


graph.add_node("respond", respond)


def output_guard(state: State, config: RunnableConfig):
    """Replicates guardrails_check_output and replaces reply if blocked."""
    # Find last AI message
    last_ai = next(
        (m for m in reversed(state["messages"]) if isinstance(m, AIMessage)), None
    )
    if not last_ai:
        return {}

    question = state.get("sanitized_question") or state.get("last_user_text", "")
    reply = last_ai.content

    is_blocked, fallback_out = guardrails_check_output(question, reply, logger_info)
    if is_blocked:
        replacement = fallback_out or getattr(
            ModelConfig, "BLOCK_MSG", "Sorry, I can’t help with that."
        )
        return {"messages": [AIMessage(content=replacement)]}
    return {}


graph.add_node("output_guard", output_guard)


def fallback(state: State, config: RunnableConfig):
    txt = (
        "I don't have the information to answer that directly. "
        "If you can share more details or a policy reference, I can try again. "
        "Otherwise I can connect you with a human colleague."
    )
    state["should_show_refs"] = False
    return {"messages": [AIMessage(content=f"[fallback] {txt}")]}


graph.add_node("fallback", fallback)


# ---------- Edges ----------
graph.add_edge(START, "route")
graph.add_edge("route", "input_guard")
graph.add_edge("input_guard", "persona_switch")


def after_persona(state: State) -> str:
    return (
        "retrieve"
        if state.get("mode") == "RAG" and not state.get("blocked_input")
        else "respond" if not state.get("blocked_input") else END
    )


graph.add_conditional_edges(
    "persona_switch",
    after_persona,
    path_map={"retrieve": "retrieve", "respond": "respond"},
)

graph.add_edge("retrieve", "extra_policy")


def after_retrieve(state: State) -> str:
    return "respond" if state.get("can_answer") else "fallback"


graph.add_conditional_edges(
    "extra_policy",
    after_retrieve,
    path_map={"respond": "respond", "fallback": "fallback"},
)

graph.add_edge("respond", "output_guard")
graph.add_edge("output_guard", END)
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
    load_policies_for_prompt: Callable[[], str] | None = None,
    top_k: int = 6,
) -> Tuple[List[Dict[str, str]], str, List[str], bool]:
    """
    Returns: (updated_messages_as_dicts, last_ai_text, used_context_chunks, should_show_refs)
    """
    lg_messages = [dict_to_msg(m) for m in messages_dict]
    cfg: RunnableConfig = {
        "configurable": {
            "models": models,
            "system_prompt": system_prompt,
            "mode": mode,
            "retriever": retriever,
            "load_policies_for_prompt": load_policies_for_prompt,
            "top_k": top_k,
        }
    }
    state = _compiled.invoke({"messages": lg_messages}, cfg)
    out_msgs = [msg_to_dict(m) for m in state["messages"]]
    last_ai = next(
        (m for m in reversed(state["messages"]) if isinstance(m, AIMessage)), None
    )
    last_ai_text = last_ai.content if last_ai else ""
    used_ctx = state.get("context", [])
    show_refs = bool(state.get("should_show_refs"))
    return out_msgs, last_ai_text, used_ctx, show_refs
