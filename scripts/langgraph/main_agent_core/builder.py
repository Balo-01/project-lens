from __future__ import annotations

from typing import Any, Dict, List, Optional

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from config.config import LoggerConfig
from scripts.langgraph.main_agent_core.helpers import normalize_history
from scripts.langgraph.main_agent_core.nodes import (
    make_n_claim,
    make_n_policy,
    n_basic,
    n_build_prompt,
    n_generate,
    n_guardrails_in,
    n_guardrails_out,
    n_maybe_clarify,
    n_prepare,
    n_retrieve,
    n_supervisor,
)
from scripts.langgraph.main_agent_core.state import AgentState
try:
    from scripts.langgraph.travel_claims_agent.graphs import build_claims_graph
except ImportError:
    # Backward compatibility: older branch versions exposed a module-level claims_graph.
    from scripts.langgraph.travel_claims_agent.graphs import claims_graph as _legacy_claims_graph

    def build_claims_graph(_retrieval_deps=None):
        return _legacy_claims_graph
from scripts.langgraph.travel_policy_agent.travel_policy_graph import build_travel_graph
from utils.logging_setup import get_loggers


def _get_module_loggers():
    return get_loggers(LoggerConfig())


def _error_fallback_answer() -> Dict[str, Any]:
    return {
        "answer": "Sorry, I hit a temporary connectivity issue while processing your request. Please try again.",
        "show_references": False,
        "context_chunks": [],
    }


def get_agent_graph(
    models: Dict[str, Any],
    *,
    retrieval_deps: Optional[Any] = None,
    persona: Optional[str] = None,
    base_system_prompt: Optional[str] = None,
):
    logger_info, logger_error = _get_module_loggers()
    builder = StateGraph(AgentState)

    builder.add_node("prepare", n_prepare)
    builder.add_node("guardrails_in", lambda s: n_guardrails_in(s, models, logger_info))
    builder.add_node("supervisor", lambda s: n_supervisor(s, models))
    builder.add_node("basic", lambda s: n_basic(s, models))

    travel_graph = build_travel_graph()
    builder.add_node("policy_create", make_n_policy(travel_graph))
    claims_graph = build_claims_graph(retrieval_deps)
    builder.add_node("claim", make_n_claim(claims_graph, logger_info))

    builder.add_node("retrieve", lambda s: n_retrieve(s, retrieval_deps))
    builder.add_node("maybe_clarify", lambda s: n_maybe_clarify(s, models))
    builder.add_node("build_prompt", n_build_prompt)
    builder.add_node("generate", lambda s: n_generate(s, models))
    builder.add_node("guardrails_out", lambda s: n_guardrails_out(s, logger_info))

    builder.add_edge(START, "prepare")

    def _route_after_prepare(state: AgentState) -> str:
        if state.get("awaiting_policy_create"):
            return "policy_create"
        elif state.get("awaiting_claim"):
            return "claim"
        return "guardrails_in"

    builder.add_conditional_edges("prepare", _route_after_prepare)

    def _route_after_input(state: AgentState) -> str:
        return END if state.get("blocked") else "supervisor"

    builder.add_conditional_edges("guardrails_in", _route_after_input)

    def _route_from_supervisor(state: AgentState) -> str:
        direction = (state.get("supervisor_direction") or "insurance").lower()
        if direction == "basic":
            return "basic"
        if direction == "claim":
            return "claim"
        if direction == "policy":
            return "retrieve"
        if direction == "policy_create":
            return "policy_create"
        return "retrieve"

    builder.add_conditional_edges("supervisor", _route_from_supervisor)

    builder.add_edge("retrieve", "maybe_clarify")
    builder.add_edge("maybe_clarify", "build_prompt")
    builder.add_edge("build_prompt", "generate")

    builder.add_edge("generate", "guardrails_out")
    builder.add_edge("basic", "guardrails_out")
    builder.add_edge("claim", "guardrails_out")
    builder.add_edge("policy_create", END)
    builder.add_edge("guardrails_out", END)

    checkpointer = MemorySaver()
    graph = builder.compile(checkpointer=checkpointer)

    def run_user_message(
        user_text: str,
        *,
        thread_id: str,
        history: Optional[List[Dict[str, Any]]] = None,
        persona_val: Optional[str] = None,
        base_prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        state_in: AgentState = {
            "user_input": str(user_text),
            "history": normalize_history(history),
            "persona": persona_val or persona,
            "base_system_prompt": base_prompt or base_system_prompt,
            "thread_id": thread_id,
        }
        cfg = {"configurable": {"thread_id": thread_id}}
        try:
            return graph.invoke(state_in, config=cfg)
        except Exception as exc:
            logger_error.exception(
                "[main_agent] graph.invoke failed for thread_id=%s: %s",
                thread_id,
                exc,
            )
            return _error_fallback_answer()

    def resume_with_human_input(
        thread_id: str,
        human_value: str,
    ) -> Dict[str, Any]:
        cfg = {"configurable": {"thread_id": thread_id}}
        try:
            return graph.invoke(Command(resume=str(human_value)), config=cfg)
        except Exception as exc:
            logger_error.exception(
                "[main_agent] graph.resume failed for thread_id=%s: %s",
                thread_id,
                exc,
            )
            return _error_fallback_answer()

    return graph, run_user_message, resume_with_human_input
