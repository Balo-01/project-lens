from __future__ import annotations

import re
from typing import Any, Callable, Dict

from langgraph.types import Command, interrupt

from config.config import ModelConfig
from scripts.langgraph.main_agent_core.helpers import (
    choose_input_redirect_fn,
    make_system_prompt,
    safe_json_from_text,
)
from scripts.langgraph.main_agent_core.prompts import (
    BASIC_SYSTEM,
    OPEN_DOMAIN_FALLBACK_INSTRUCTIONS,
    SUPERVISOR_SYSTEM,
)
from scripts.langgraph.shared.chunk_utils import _pack_chunks
from scripts.langgraph.main_agent_core.state import AgentState, Direction
from scripts.langgraph.travel_policy_agent.travel_agent_state import initial_state
from scripts.langgraph.travel_policy_agent.utils import get_last_message
from scripts.vector_store.retriever import retrieve_context
from utils.chat_utils import process_question
from utils.guardrails_utils import guardrails_check_input, guardrails_check_output
from utils.prompt_builder import build_prompt


def n_prepare(state: AgentState) -> AgentState:
    if not state.get("base_system_prompt"):
        state["base_system_prompt"] = make_system_prompt()
    return state


def n_guardrails_in(
    state: AgentState, models: Dict[str, Any], logger_info: Any
) -> AgentState:
    question = state.get("user_input", "")
    base_prompt = state.get("base_system_prompt") or ""
    input_redirect_fn = choose_input_redirect_fn()

    blocked, sanitized = guardrails_check_input(
        question,
        logger_info,
        lambda: input_redirect_fn(
            models.get("basic"),
            base_prompt,
            question,
            logger_info,
        ),
        ModelConfig,
    )
    state["blocked"] = bool(blocked)
    state["sanitized_question"] = sanitized if sanitized else question

    if state["blocked"]:
        state["answer"] = state["sanitized_question"]
        state["show_references"] = False
    return state


def n_supervisor(state: AgentState, models: Dict[str, Any]) -> AgentState:
    def _classify(q: str) -> Dict[str, Any]:
        raw = process_question(
            q,
            models,
            SUPERVISOR_SYSTEM,
            state.get("history", []),
        )
        data = safe_json_from_text(raw)
        direction = (data.get("direction") or "").strip().lower()
        answer = (data.get("answer") or "").strip()

        valid: set = {
            "claim",
            "policy",
            "policy_create",
            "insurance",
            "basic",
            "clarify",
        }
        if direction not in valid:
            lower = q.lower()
            create_verbs = r"(create|buy|purchase|get|start|begin|open|issue|apply|enroll|subscribe|sign\s*up|quote|bind|set\s*up|take\s*out|obtain|need|want)"
            objects = r"(policy|coverage|insurance|plan|travel\s+insurance|insurance\s+policy)"
            if re.search(
                rf"\b{create_verbs}\b(?:\W|\s){{0,30}}\b{objects}\b", lower
            ) or re.search(rf"\b{objects}\b(?:\W|\s){{0,30}}\b{create_verbs}\b", lower):
                direction = "policy_create"
            elif re.search(r"\bclaim|accident|incident|adjuster|payout|loss\b", lower):
                direction = "claim"
            elif re.search(
                r"\bpolicy|premium|renew|cancel|endorsement|coverage|policy\s*#|policy\s*number\b",
                lower,
            ):
                direction = "policy"
            elif re.search(
                r"\bhi|hello|hey|thanks|thank you|who are you|help\b", lower
            ):
                direction = "basic"
            else:
                direction = "insurance"
        return {"answer": answer, "direction": direction}

    if state.get("policy_pdf_path"):
        state["policy_pdf_path"] = ""

    result = _classify(state["sanitized_question"])
    direction: Direction = result["direction"]
    answer = result["answer"]

    if direction == "clarify":
        state["clarifier_prompt"] = (
            answer or "Could you clarify with the missing detail?"
        )
        value = interrupt(
            {
                "type": "clarification",
                "question": state["clarifier_prompt"],
                "reason": "Supervisor requires additional detail.",
            }
        )
        state["clarification_value"] = value if isinstance(value, str) else str(value)
        state["sanitized_question"] = (
            state["sanitized_question"]
            + "\n\nUser clarification: "
            + state["clarification_value"]
        )
        result = _classify(state["sanitized_question"])
        direction = result["direction"]
        answer = result["answer"]

    state["supervisor_direction"] = direction
    state["supervisor_answer"] = answer
    state["awaiting_policy_create"] = direction == "policy_create"

    if direction == "claim":
        state["awaiting_claim"] = True

    return state


def n_retrieve(state: AgentState, retrieval_deps: Any = None) -> AgentState:
    q = state["sanitized_question"]
    raw_chunks = (
        retrieve_context(q, retrieval_deps) if retrieval_deps is not None else []
    )
    state["context_chunks"] = _pack_chunks(raw_chunks)
    state["rag_found"] = bool(state["context_chunks"])
    return state


def n_maybe_clarify(state: AgentState, models: Dict[str, Any]) -> AgentState:
    _ = models
    if state.get("context_chunks"):
        state["use_open_domain"] = False
        return state

    state["use_open_domain"] = True
    state["clarifier_prompt"] = None
    state["clarification_value"] = None
    return state


def n_build_prompt(state: AgentState) -> AgentState:
    question = state["sanitized_question"]

    if state.get("use_open_domain"):
        state["prompt_to_answer"] = build_prompt(
            [], question, OPEN_DOMAIN_FALLBACK_INSTRUCTIONS
        )
        return state

    base_prompt = state.get("base_system_prompt") or ""
    from utils.prompt_utils import RAG_EXTRA_INSTRUCTIONS

    rag_system_prompt = base_prompt + "\n\n" + RAG_EXTRA_INSTRUCTIONS
    only_text_chunks = [c.get("content", "") for c in state.get("context_chunks", [])]

    state["prompt_to_answer"] = build_prompt(
        only_text_chunks, question, rag_system_prompt
    )
    return state


def n_generate(state: AgentState, models: Dict[str, Any]) -> AgentState:
    reply = process_question(
        state["sanitized_question"],
        models,
        state["prompt_to_answer"],
        state.get("history", []),
    )
    state["answer"] = reply
    if state.get("use_open_domain"):
        state["show_references"] = False
    return state


def n_basic(state: AgentState, models: Dict[str, Any]) -> AgentState:
    sup_ans = (state.get("supervisor_answer") or "").strip()
    if sup_ans:
        state["answer"] = sup_ans
    else:
        state["answer"] = process_question(
            state["sanitized_question"],
            models,
            BASIC_SYSTEM,
            state.get("history", []),
        )
    state["show_references"] = False
    return state


def make_n_claim(
    claims_graph: Any, logger_info: Any
) -> Callable[[AgentState], AgentState]:
    def n_claim(state: AgentState) -> AgentState:
        thread_id = state.get("thread_id")
        if not thread_id:
            raise RuntimeError("thread_id missing in AgentState for claims subgraph")
        persona_val = (state.get("persona") or "policyholder").strip().lower()
        cfg = {"configurable": {"thread_id": thread_id}}

        if not state.get("claim_snapshot"):
            inner_state = {
                "messages": state.get("history", []),
                "persona": [persona_val],
                "context_chunks": [],
            }
            delta = claims_graph.invoke(inner_state, cfg)

            if "__interrupt__" in delta:
                intr = (delta["__interrupt__"] or [None])[0]
                value = getattr(intr, "value", intr)
                question = (
                    value.get("question") if isinstance(value, dict) else str(value)
                )

                return {
                    "answer": question,
                    "__interrupt__": delta["__interrupt__"],
                    "awaiting_claim": True,
                    "claim_snapshot": delta,
                    "context_chunks": delta.get("context_chunks", []),
                    "rag_found": bool(delta.get("context_chunks", [])),
                    "show_references": bool(delta.get("context_chunks", [])),
                }
        else:
            user_input = state.get("user_input") or ""
            new_persona = (state.get("persona") or "policyholder").strip().lower()
            delta = claims_graph.invoke(
                Command(resume={"user_input": user_input, "persona": new_persona}),
                config=cfg,
            )

            if "__interrupt__" in delta:
                intr = (delta["__interrupt__"] or [None])[0]
                value = getattr(intr, "value", intr)
                question = (
                    value.get("question") if isinstance(value, dict) else str(value)
                )

                return {
                    "answer": question,
                    "__interrupt__": delta["__interrupt__"],
                    "awaiting_claim": True,
                    "claim_snapshot": delta,
                    "context_chunks": delta.get("context_chunks", []),
                    "rag_found": bool(delta.get("context_chunks", [])),
                    "show_references": bool(delta.get("context_chunks", [])),
                }

        state["answer"] = (
            get_last_message(delta, role="assistant")
            or "Your claim has been processed."
        )
        state["context_chunks"] = delta.get("context_chunks", [])
        state["rag_found"] = bool(delta.get("context_chunks", []))
        state["show_references"] = bool(delta.get("context_chunks", []))
        state["awaiting_claim"] = False
        state["claim_snapshot"] = {}
        logger_info.info(f"Context chunks: {state['context_chunks']}")
        return state

    return n_claim


def make_n_policy(travel_graph: Any) -> Callable[[AgentState], AgentState]:
    def n_policy(state: AgentState) -> AgentState:
        thread_id = state.get("thread_id")
        if not thread_id:
            raise RuntimeError("thread_id missing in AgentState for policy subgraph")
        cfg = {"configurable": {"thread_id": thread_id}}

        if not state.get("policy_snapshot"):
            inner_state = initial_state.copy()
            inner_state["persona"] = (
                (state.get("persona") or "policyholder").strip().lower()
            )
            inner_state["thread_id"] = thread_id
            delta = travel_graph.invoke(inner_state, cfg)

            if "__interrupt__" in delta:
                intr = (delta["__interrupt__"] or [None])[0]
                question = ""
                if intr:
                    value = getattr(intr, "value", intr)
                    if isinstance(value, dict):
                        question = (value.get("question") or "").strip()
                    elif isinstance(value, str):
                        question = value.strip()

                    from config.config import TravelAgentConfig

                    return {
                        "answer": f"{TravelAgentConfig.TRAVEL_POLICY_AGENT_WELCOME_MESSAGE}\n\n{question}",
                        "__interrupt__": delta["__interrupt__"],
                        "awaiting_policy_create": True,
                        "policy_snapshot": delta,
                    }
        else:
            new_persona = (state.get("persona") or "policyholder").strip().lower()
            user_input = state.get("user_input") or ""

            delta = travel_graph.invoke(
                Command(
                    resume=user_input,
                    update={"persona": new_persona, "thread_id": thread_id},
                ),
                config=cfg,
            )

            if "__interrupt__" in delta:
                intr = (delta["__interrupt__"] or [None])[0]
                question = ""
                if intr:
                    value = getattr(intr, "value", intr)
                    if isinstance(value, dict):
                        question = (value.get("question") or "").strip()
                    elif isinstance(value, str):
                        question = value.strip()

                    return {
                        "answer": question,
                        "__interrupt__": delta["__interrupt__"],
                        "awaiting_policy_create": True,
                        "policy_snapshot": delta,
                        "policy_pdf_path": delta.get("policy_pdf_path") or "",
                    }

        state["answer"] = (
            get_last_message(delta, role="assistant")
            or "Your travel insurance policy request has been processed."
        )
        state["policy_pdf_path"] = delta.get("policy_pdf_path")
        state["awaiting_policy_create"] = False
        state["policy_snapshot"] = {}
        return state

    return n_policy


def n_guardrails_out(state: AgentState, logger_info: Any) -> AgentState:
    is_blocked, fallback_out = guardrails_check_output(
        state["sanitized_question"], state["answer"], logger_info
    )
    if is_blocked:
        state["answer"] = fallback_out or getattr(
            ModelConfig, "BLOCK_MSG", "Sorry, I can't help with that."
        )
        state["show_references"] = False
        return state

    if state.get("use_open_domain"):
        state["show_references"] = False
        return state

    normalized = " ".join((state["answer"] or "").lower().split())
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
    state["show_references"] = not any(x in normalized for x in fallback_phrases)
    return state
