# scripts/langgraph/main_agent.py
from typing import Annotated, List, Dict, Any, Tuple
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig  # <-- use config

from utils.chat_utils import process_question
from utils.logging_setup import get_loggers
from config.config import LoggerConfig

logger_info, logger_error = get_loggers(LoggerConfig())


# ---------- Helpers: dict ↔ BaseMessage ----------
def dict_to_msg(d: Dict[str, Any]) -> BaseMessage:
    role = d.get("role")
    content = d.get("content", "")
    if role == "user":
        return HumanMessage(content=content)
    elif role == "assistant":
        return AIMessage(content=content)
    # system/tool/etc. — coerce to AI msg so add_messages can append
    return AIMessage(content=content)


def msg_to_dict(m: BaseMessage) -> Dict[str, str]:
    role = "assistant" if m.type == "ai" else "user" if m.type == "human" else m.type
    return {"role": role, "content": m.content}


# ---------- LangGraph State ----------
class State(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]


graph_builder = StateGraph(State)


# ---------- Single node that calls your process_question ----------
def chatbot(state: State, config: RunnableConfig):  # <-- accept config
    # safely read runtime deps from config.configurable
    cfg = config.get("configurable") or {}
    models = cfg.get("models")
    system_prompt = cfg.get("system_prompt")

    # Find latest human turn
    last_human = next(
        (m for m in reversed(state["messages"]) if isinstance(m, HumanMessage)), None
    )
    user_text = last_human.content if last_human else ""

    # Convert graph messages to your dict shape for process_question (if it expects dicts)
    dict_messages: List[Dict[str, str]] = [msg_to_dict(m) for m in state["messages"]]

    logger_info.info(
        "chatbot node: last_human=%s, has_models=%s", bool(last_human), bool(models)
    )

    reply = process_question(
        user_text,
        models,  # pulled from config
        system_prompt,  # pulled from config
        dict_messages,
    )

    if not isinstance(reply, AIMessage):
        reply = AIMessage(content=str(reply))

    return {"messages": [reply]}


graph_builder.add_node("chatbot", chatbot)
graph_builder.add_edge(START, "chatbot")
graph_builder.add_edge("chatbot", END)
_graph = graph_builder.compile()


# ---------- Public function Streamlit will call ----------
def run_chat_turn(
    messages_dict: List[Dict[str, str]],
    models=None,
    system_prompt: str | None = None,
) -> Tuple[List[Dict[str, str]], str]:
    """
    Convert Streamlit dict messages → LangGraph messages, run one step,
    return (updated_messages_as_dicts, last_ai_text).
    """
    lg_messages = [dict_to_msg(m) for m in messages_dict]

    # PASS RUNTIME PARAMS VIA CONFIG (second arg)
    cfg: RunnableConfig = {
        "configurable": {
            "models": models,
            "system_prompt": system_prompt,
            # you can add more here later (e.g., "thread_id", "persona", etc.)
        }
    }

    logger_info.info(
        "Invoking graph (msgs=%d, cfg_keys=%s)",
        len(lg_messages),
        list(cfg.get("configurable", {}).keys()),
    )

    result_state = _graph.invoke({"messages": lg_messages}, cfg)

    out_msgs = [msg_to_dict(m) for m in result_state["messages"]]
    last_ai = next(
        (m for m in reversed(result_state["messages"]) if isinstance(m, AIMessage)),
        None,
    )
    last_ai_text = last_ai.content if last_ai else ""

    return out_msgs, last_ai_text
