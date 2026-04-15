"""
LangGraph workflow for an insurance assistant with a SUPERVISOR router.

Overview:
    - A SUPERVISOR node classifies each user input into one of:
        * "claim"     → future claim workflow (placeholder node here)
        * "policy"    → future policy workflow (placeholder node here)
        * "insurance" → routes to the RAG pipeline (retrieve → build → generate)
        * "basic"     → small talk/meta/help responses without RAG
        * "clarify"   → Human-in-the-loop (HITL) clarification; supervisor asks 1 question,
                         waits for user input, then re-classifies and proceeds.
    - HITL is supported via `langgraph.types.interrupt` / resume flow (already handled in app.py).
    - Input/output guardrails are applied at the boundaries.

Public API:
    get_agent_graph(models, persona=None, base_system_prompt=None) -> (graph, run_user_message, resume_with_human_input)
"""

from __future__ import annotations

import json
import re
from typing import TypedDict, Optional, List, Dict, Literal, Any, Callable, Tuple

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import MemorySaver

from utils.prompt_utils import (
    RAG_EXTRA_INSTRUCTIONS,
    generate_system_prompt,
    Persona,
    Tone,
    Domain,
)
from utils.policy_setup import policy_prompt_builder
from utils.prompt_builder import build_prompt
from scripts.vector_store.retriever import retrieve_context
from utils.chat_utils import (
    process_question,
    _attempt_input_redirect_openai,
    _attempt_input_redirect_langchain,
)
from utils.guardrails_utils import guardrails_check_input, guardrails_check_output
from config.config import ModelConfig, LoggerConfig, TravelAgentConfig
from config.paths import POLICY_SOURCE_PDF

from utils.logging_setup import get_loggers
from scripts.langgraph.travel_policy_agent.travel_policy_graph import build_travel_graph
from scripts.langgraph.travel_policy_agent.travel_agent_state import initial_state
from scripts.langgraph.travel_policy_agent.utils import get_last_message

from scripts.langgraph.travel_claims_agent.graphs import build_claims_graph

logger_info, logger_error = get_loggers(LoggerConfig())

# ======================== Types & State ========================

Direction = Literal["claim", "policy", "policy_create", "insurance", "basic", "clarify"]


class AgentState(TypedDict, total=False):
    """Mutable state persisted and passed between LangGraph nodes.

    Keys:
        user_input: Raw user message (latest utterance).
        persona: Optional persona identifier (string value).
        base_system_prompt: Full system prompt used for generation and RAG context.
        history: Conversation history in `{"role": "...", "content": "..."}` format.
        blocked: Whether the input guardrails blocked the message.
        sanitized_question: Sanitized/normalized question (guardrails output).

        supervisor_answer: Short answer or clarification question emitted by the supervisor.
        supervisor_direction: Routing decision from the supervisor, one of:
            "claim" | "policy" | "insurance" | "basic" | "clarify".

        context_chunks: Retrieved RAG chunks in a JSON-safe format.
        extra_policy_context: Additional policy text included in RAG prompts.

        # HITL
        clarifier_prompt: Clarification question to the user (HITL).
        clarification_value: User-provided answer to the clarifier (resume payload).

        # Generation
        prompt_to_answer: The full prompt given to the LLM to produce the final answer.
        answer: Final assistant reply.

        # UX flags
        show_references: Whether the UI should display references for the last RAG answer.

        # NEW flags controlling behavior
        rag_found: Whether retrieval found any chunks.
        use_open_domain: Whether to bypass RAG-style prompting and answer from general knowledge.
    """

    # input
    user_input: str

    # config
    persona: Optional[str]
    base_system_prompt: Optional[str]

    # conversation history
    history: List[Dict[str, str]]

    # guardrails (input)
    blocked: bool
    sanitized_question: str

    # SUPERVISOR structured output
    supervisor_answer: Optional[str]
    supervisor_direction: Optional[Direction]

    # retrieval
    context_chunks: List[Dict[str, Any]]
  

    # human-in-the-loop
    clarifier_prompt: Optional[str]
    clarification_value: Optional[str]

    # generation
    prompt_to_answer: str
    answer: str

    # UI signal for references
    show_references: bool

    # NEW: RAG/open-domain control
    rag_found: bool
    use_open_domain: bool
    
    # Policy subgraph state
    awaiting_policy_create: bool
    thread_id: Optional[str]
    policy_snapshot: Dict[str, Any]
    policy_pdf_path: Optional[str]

    # Claim subgraph state
    awaiting_claim: bool
    claim_snapshot: Dict[str, Any]
    claim_pdf_path: Optional[str]


# ======================== Prompts ========================

SUPERVISOR_SYSTEM = """You are SUPERVISOR, a strict router for an insurance assistant.

Your task:
1) Classify the user's message into EXACTLY ONE of:
   - "claim"     → Filing a claim, claim status, payout, adjuster, incident/accident, claim number.
   - "policy"    → Policy details/number, coverage limits, endorsements, premium, renew/cancel/bind, billing/account.
   - "policy_create" → User wants to create/start/sign/open/apply/buy/get/quote a NEW insurance policy/coverage/plan now or for a concrete upcoming need. If prompted for a car or auto policy ask for clarification or prompt the user that auto policy or car policy are not available.
   - "insurance" → General insurance or product knowledge that should use the RAG agent (docs retrieval).
   - "basic"     → Greetings/small talk/meta-chat like "hi", "thanks", "who are you", etc.
2) If the user message is missing critical details (e.g., dates, policy or claim identifiers) and you cannot proceed, set direction to "clarify" and produce ONE short question asking for the exact missing detail.
3) Output STRICT JSON ONLY, no extra text.

Schema:
{
  "answer": "<short response or single clarification question>",
  "direction": "claim" | "policy" | "policy_create" | "insurance" | "basic" | "clarify"
}

Rules:
- If "basic": "answer" MUST be the final short reply (no follow-ups needed).
- If "clarify": "answer" MUST be ONE crisp question (<= 20 words).
- If "claim" or "policy": keep "answer" short acknowledgment like "Got it — Claim/policy flows will take care of this."
- If "insurance": keep "answer" short acknowledgment like "I'll look that up."
- If the user expresses intent to create/start/make/open/begin/purchase/append/start/buy/get/quote/bind an insurance policy/coverage/plan → "policy_create".

Be terse, neutral, and compliant.
"""
"""System prompt used by the supervisor to perform classification and decide routing.

This string is a concrete prompt handed to the LLM. It enforces:
    - single-class classification,
    - structured JSON output: {"answer": str, "direction": str},
    - a 'clarify' mode that triggers HITL.
"""

OPEN_DOMAIN_FALLBACK_INSTRUCTIONS = """You are an insurance assistant.
No internal documents were retrieved for this question. Answer from general insurance knowledge.
If the question mentions specific markets or institutions (e.g., Lloyd's of London), provide a concise, accurate overview.
Do NOT claim that you must escalate to a human merely because internal docs are missing.
Do NOT invent or imply internal company policies; if the user asks about company-specific rules and you don’t know them, say so plainly.
Be clear, neutral, and helpful. Keep the answer focused and correct. No citations or references.
"""
"""Open-domain fallback instructions used when RAG retrieval returns no results.

Goals:
    - Provide a helpful, accurate answer using general knowledge.
    - Avoid the "escalate to human review" fallback when internal docs are absent.
    - Avoid implying company-specific policies when unknown.
"""


BASIC_SYSTEM = """You are a concise, friendly assistant. The user message is small talk or a simple meta request.
Respond briefly and helpfully. Avoid policy/claim specifics or citations.
"""
"""System prompt for small-talk/meta responses without invoking RAG."""


# ======================== Helpers ========================


def _pack_chunk(c: Dict[str, Any]) -> Dict[str, Any]:
    """
    Shape a raw retriever chunk into the structure expected by coverage_answer.py.

    Output keys:
      - content: str
      - document_source: str
      - chunk_id: int | str
      - chunk_metadata: {"page": int}
      - cosine_score: float
      - ensemble_score: float
    """
    out: Dict[str, Any] = {}

    # content
    content = c.get("content") or c.get("page_content") or c.get("text") or ""
    out["content"] = str(content)

    md = c.get("metadata") or {}

    # document_source
    doc_src = c.get("document_source") or md.get("document_source") or md.get("source")
    if doc_src is not None:
        out["document_source"] = str(doc_src)

    # chunk_id
    cid = c.get("chunk_id") or md.get("chunk_id") or c.get("id") or md.get("id")
    if cid is not None:
        try:
            out["chunk_id"] = int(cid) if str(cid).isdigit() else str(cid)
        except (TypeError, ValueError):
            out["chunk_id"] = str(cid)

    # chunk_metadata.page
    page = (c.get("chunk_metadata") or {}).get("page")
    if page is None:
        page = md.get("page")
    if page is not None:
        try:
            page = int(page)
        except (TypeError, ValueError):
            pass
        out["chunk_metadata"] = {"page": page}

    # cosine_score
    cos = c.get("cosine_score")
    if cos is None:
        cos = md.get("cosine_score") or c.get("score")
    if cos is not None:
        try:
            out["cosine_score"] = float(cos)
        except (TypeError, ValueError):
            pass

    # ensemble_score (optional)
    ens = c.get("ensemble_score") or md.get("ensemble_score")
    if ens is not None:
        try:
            out["ensemble_score"] = float(ens)
        except (TypeError, ValueError):
            pass

    return out


def _pack_chunks(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Map a list of raw chunks to a JSON-safe list of chunk dictionaries.

    Args:
        chunks: List of raw chunk dictionaries from the retriever.
    """
    return [_pack_chunk(c) for c in chunks]


def _normalize_history(hist: Optional[List[Dict[str, Any]]]) -> List[Dict[str, str]]:
    """Normalize chat history to tiny dicts with string-typed fields.

    Args:
        hist: Possibly mixed-type history items.

    Returns:
        List[Dict[str, str]]: Clean list of messages as {"role": str, "content": str}.
    """
    if not hist:
        return []
    out: List[Dict[str, str]] = []
    for m in hist:
        role = str(m.get("role", "user"))
        content = str(m.get("content", ""))
        out.append({"role": role, "content": content})
    return out


def _make_system_prompt() -> str:
    """Build the base system prompt combining persona/tone/domain and policy text.

    Returns:
        str: Full system prompt used by the agent and RAG flow.
    """
    main_prompt = generate_system_prompt(
        persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
        tone=Tone.GENERAL_TONE_PROMPT,
        domain=Domain.INSURANCE_DOMAIN_PROMPT,
    )
    policy_prompt = policy_prompt_builder(
        pdf_paths=[POLICY_SOURCE_PDF],
        max_pages=None,
        size_cap_mb=80,
        clean=True,
        band_lines=3,
    )
    return main_prompt + "\n\n" + policy_prompt


def _choose_input_redirect_fn() -> Callable[..., str]:
    """Choose the input-redirect probe for input guardrails.

    Returns:
        Callable[..., str]: Function that probes a model to assist input guardrails.
    """
    return (
        _attempt_input_redirect_openai
        if ModelConfig.OPTION == "VANILLA"
        else _attempt_input_redirect_langchain
    )


def _safe_json_from_text(text: str) -> Dict[str, Any]:
    """Best-effort JSON extraction from an LLM text response.

    Strategy:
        1) Try to parse the entire text as JSON.
        2) Fallback: find the first {...} block and parse.
        3) Fallback: regex for "direction" and "answer" keys.

    Args:
        text: Raw model output.

    Returns:
        dict: Parsed key/values if possible; otherwise a partial dict.
    """
    text = text.strip()
    # Direct attempt
    try:
        if text.startswith("{") and text.endswith("}"):
            return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Find first JSON object in text
    try:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            cand = text[start : end + 1]
            return json.loads(cand)
    except json.JSONDecodeError:
        pass

    # Minimal salvage: regex for keys
    direction_match = re.search(r'"direction"\s*:\s*"([^"]+)"', text)
    answer_match = re.search(r'"answer"\s*:\s*"([^"]+)"', text)
    out: Dict[str, Any] = {}
    if answer_match:
        out["answer"] = answer_match.group(1)
    if direction_match:
        out["direction"] = direction_match.group(1)
    return out


# ======================== Nodes ========================


def n_prepare(state: AgentState) -> AgentState:
    """Ensure `base_system_prompt` exists in state.

    Mutation:
        - Sets `base_system_prompt` if missing.

    Args:
        state: Current agent state.

    Returns:
        AgentState: The updated state (same object) with system prompt guaranteed.
    """
    if not state.get("base_system_prompt"):
        state["base_system_prompt"] = _make_system_prompt()
    return state


def n_guardrails_in(state: AgentState, models: Dict[str, Any]) -> AgentState:
    """Apply input guardrails and optionally short-circuit.

    Behavior:
        - Invokes input guardrails with a light model probe.
        - Sets `sanitized_question` and `blocked`.
        - If blocked: sets `answer` and `show_references=False`.

    Args:
        state: Current agent state (must include `user_input`).
        models: Model registry used for guardrail probe.

    Returns:
        AgentState: Updated state with guardrail results. If blocked, graph will end.
    """
    question = state.get("user_input", "")
    base_prompt = state.get("base_system_prompt") or ""
    input_redirect_fn = _choose_input_redirect_fn()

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
    """Route the turn by classifying the sanitized question.

    Behavior:
        - Calls the LLM with `SUPERVISOR_SYSTEM` to get structured JSON:
            {"answer": str, "direction": "claim"|"policy"|"policy_create"|"insurance"|"basic"|"clarify"}
        - If direction == "clarify": interrupts graph to request missing info,
          appends the user clarification into `sanitized_question`, and re-classifies.

    Writes:
        - supervisor_answer
        - supervisor_direction
        - clarifier_prompt / clarification_value (when HITL occurs)

    Args:
        state: Current agent state (requires `sanitized_question` and optional `history`).
        models: Model registry for `process_question`.

    Returns:
        AgentState: Updated state including supervisor outputs (direction/answer).
    """

    def _classify(q: str) -> Dict[str, Any]:
        """Inner helper to classify a single string with structured JSON output.

        Args:
            q: Question to classify.

        Returns:
            dict: {"answer": str, "direction": str}
        """
        raw = process_question(
            q,
            models,
            SUPERVISOR_SYSTEM,
            state.get("history", []),
        )
        data = _safe_json_from_text(raw)
        direction = (data.get("direction") or "").strip().lower()
        answer = (data.get("answer") or "").strip()

        # Guardrail direction if malformed
        valid: set = {"claim", "policy", "policy_create", "insurance", "basic", "clarify"}
        if direction not in valid:
            lower = q.lower()
            create_verbs = r"(create|buy|purchase|get|start|begin|open|issue|apply|enroll|subscribe|sign\s*up|quote|bind|set\s*up|take\s*out|obtain|need|want)"
            objects = r"(policy|coverage|insurance|plan|travel\s+insurance|insurance\s+policy)"
            if re.search(rf"\b{create_verbs}\b(?:\W|\s){{0,30}}\b{objects}\b", lower) or \
               re.search(rf"\b{objects}\b(?:\W|\s){{0,30}}\b{create_verbs}\b", lower):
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
    
    # Clear any stale policy PDF path
    if state.get("policy_pdf_path"):
        state["policy_pdf_path"] = ""

    # First pass classification
    result = _classify(state["sanitized_question"])
    direction: Direction = result["direction"]  # type: ignore
    answer = result["answer"]

    # If clarification is required, ask and then re-classify with appended info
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
        direction = result["direction"]  # type: ignore
        answer = result["answer"]

    state["supervisor_direction"] = direction
    state["supervisor_answer"] = answer
    
    # Mark awaiting_policy if routed to policy subgraph

    state["awaiting_policy_create"] = (direction == "policy_create")

    if direction == "claim":
        state["awaiting_claim"] = True
        
    return state


def n_retrieve(state: AgentState, retrieval_deps) -> AgentState:
    """Retrieve RAG context and optional static policy context.

    Behavior:
        - Calls `retrieve_context` using `sanitized_question`.
        - Normalizes chunks.
        - Loads extra static policy context.
        - Sets `rag_found` True/False accordingly.

    Args:
        state: Current agent state (requires `sanitized_question`).

    Returns:
        AgentState: Updated state with `context_chunks` and `rag_found`.
    """
    q = state["sanitized_question"]
    raw_chunks = retrieve_context(q, retrieval_deps) or []
    state["context_chunks"] = _pack_chunks(raw_chunks)
    state["rag_found"] = bool(state["context_chunks"])
    return state


def n_maybe_clarify(state: AgentState, models: Dict[str, Any]) -> AgentState:
    """(Modified) RAG-path behavior when retrieval returns empty.

    CHANGE:
        Previously, when no `context_chunks` were found, we asked the user for a clarification.
        Now, for general insurance questions we *skip* HITL here and answer from open-domain knowledge.

    Behavior:
        - If `context_chunks` exist: do nothing (proceed with RAG).
        - If none: set `use_open_domain=True` and DO NOT interrupt.

    Args:
        state: Current agent state with `sanitized_question` and possibly empty `context_chunks`.
        models: Model registry (unused here but kept for signature consistency).

    Returns:
        AgentState: Updated state (may set `use_open_domain=True`) or unchanged if context exists.
    """
    if state.get("context_chunks"):
        state["use_open_domain"] = False
        return state

    # No RAG evidence → open-domain fallback
    state["use_open_domain"] = True

    # Also ensure no stale clarifier
    state["clarifier_prompt"] = None
    state["clarification_value"] = None
    return state


def n_build_prompt(state: AgentState) -> AgentState:
    """Assemble the final prompt for the generator.

    Composition:
        - If `use_open_domain` is True:
            * System prompt: OPEN_DOMAIN_FALLBACK_INSTRUCTIONS (no RAG constraints)
            * Context: none
            * Question: `sanitized_question`
        - Else (RAG mode):
            * System: base system prompt + `RAG_EXTRA_INSTRUCTIONS`
            * Context: retrieved chunks + full static policy context (if present)
            * Question: `sanitized_question`

    Args:
        state: Current agent state (requires `sanitized_question`).

    Returns:
        AgentState: Updated state with `prompt_to_answer`.
    """
    question = state["sanitized_question"]

    if state.get("use_open_domain"):
        # Open-domain: no RAG extras, no policy injection
        state["prompt_to_answer"] = build_prompt(
            [],  # no external context
            question,
            OPEN_DOMAIN_FALLBACK_INSTRUCTIONS,
        )
        return state

    # RAG mode
    base_prompt = state.get("base_system_prompt") or ""
    rag_system_prompt = base_prompt + "\n\n" + RAG_EXTRA_INSTRUCTIONS

    only_text_chunks = [c.get("content", "") for c in state.get("context_chunks", [])]


    state["prompt_to_answer"] = build_prompt(
        only_text_chunks,
        question,
        rag_system_prompt,
    )
    return state


def n_generate(state: AgentState, models: Dict[str, Any]) -> AgentState:
    """Generate the final answer from the assembled prompt.

    Behavior:
        - Calls `process_question` with the prepared `prompt_to_answer`.
        - If `use_open_domain` is True: force `show_references=False` (no citations).

    Args:
        state: Current agent state (requires `prompt_to_answer`).
        models: Model registry for `process_question`.

    Returns:
        AgentState: Updated state with `answer` (and `show_references` toggle).
    """
    reply = process_question(
        state["sanitized_question"],
        models,
        state["prompt_to_answer"],
        state.get("history", []),
    )
    state["answer"] = reply
    # Hide references when answering from general knowledge
    if state.get("use_open_domain"):
        state["show_references"] = False
    return state


def n_basic(state: AgentState, models: Dict[str, Any]) -> AgentState:
    """Respond to small-talk/meta messages without RAG.

    Behavior:
        - Uses supervisor's ready-made answer if present.
        - Otherwise generates a brief reply via `BASIC_SYSTEM`.
        - Disables references.

    Args:
        state: Current agent state (may include `supervisor_answer`).
        models: Model registry for `process_question`.

    Returns:
        AgentState: Updated state with `answer`, `show_references=False`.
    """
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


def make_n_claim(claims_graph) -> Callable[[AgentState], AgentState]:
    """
    Node factory for the claims (FNOL + Status) subgraph.
    Supports human-in-the-loop (interrupt) and persona awareness.
    """
    def n_claim(state: AgentState) -> AgentState:
        thread_id = state.get("thread_id")
        if not thread_id:
            raise RuntimeError("thread_id missing in AgentState for claims subgraph")
        persona_val = (state.get("persona") or "policyholder").strip().lower()
        cfg = {"configurable": {"thread_id": thread_id}}

        # --- initial invoke ---
        if not state.get("claim_snapshot"):
            # inject persona for broker/policyholder handling
            inner_state = {
                "messages": state.get("history", []),
                "persona": [persona_val],
                "context_chunks": [],
            }
            delta = claims_graph.invoke(inner_state, cfg)

            # --- check for HITL interrupt ---
            if "__interrupt__" in delta:
                intr = (delta["__interrupt__"] or [None])[0]
                value = getattr(intr, "value", intr)
                question = (value.get("question") if isinstance(value, dict)
                            else str(value))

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
            # --- resume path ---
            user_input = state.get("user_input") or ""
            new_persona = (state.get("persona") or "policyholder").strip().lower()
            delta = claims_graph.invoke(
                Command(resume={"user_input":user_input, "persona": new_persona}),
                config=cfg
            )

            if "__interrupt__" in delta:
                intr = (delta["__interrupt__"] or [None])[0]
                value = getattr(intr, "value", intr)
                question = (value.get("question") if isinstance(value, dict)
                            else str(value))

                return {
                    "answer": question,
                    "__interrupt__": delta["__interrupt__"],
                    "awaiting_claim": True,
                    "claim_snapshot": delta,
                    "context_chunks": delta.get("context_chunks", []),
                    "rag_found": bool(delta.get("context_chunks", [])),
                    "show_references": bool(delta.get("context_chunks", [])),
                }

        # --- normal completion ---
        state["answer"] = get_last_message(delta, role="assistant") or "Your claim has been processed."
        state["context_chunks"] = delta.get("context_chunks", [])
        state["rag_found"] = bool(delta.get("context_chunks", []))
        state["show_references"] = bool(delta.get("context_chunks", []))
        state["awaiting_claim"] = False
        state["claim_snapshot"] = {}
        logger_info.info(f"Context chunks: {state['context_chunks']}")

        return state

    return n_claim


def make_n_policy(travel_graph) -> Callable[[AgentState], AgentState]:
    """
    Node factory for the policy intake subgraph.

    This node manages the travel policy intake flow:
    - On first entry, initializes the policy state and invokes the travel policy subgraph.
    - If an interrupt is returned (e.g., missing info), propagates the question and snapshot for resume.
    - On resume, continues the intake with user input and updated persona.
    - On completion, returns the assistant's answer and any generated PDF path.

    Args:
        travel_graph: The compiled LangGraph subgraph for travel policy intake.

    Returns:
        n_policy: A LangGraph node function that manages policy intake, HITL interrupts, and resume logic.
    """
    def n_policy(state: AgentState) -> AgentState:
        thread_id = state.get("thread_id")
        if not thread_id:
            raise RuntimeError("thread_id missing in AgentState for policy subgraph")
        cfg = {"configurable": {"thread_id": thread_id}}
        
        if not state.get("policy_snapshot"):
            inner_state = initial_state.copy()
            inner_state["persona"] = (state.get("persona") or "policyholder").strip().lower()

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
                Command(resume=user_input, update={"persona": new_persona}),
                config=cfg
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

        state["answer"] = get_last_message(delta, role="assistant") or "Your travel insurance policy request has been processed."
        state["policy_pdf_path"] = delta.get("policy_pdf_path")
        state["awaiting_policy_create"] = False
        state["policy_snapshot"] = {}
        return state
    return n_policy


def n_guardrails_out(state: AgentState) -> AgentState:
    """Apply output guardrails and decide whether to show references.

    Behavior:
        - If blocked by output guardrails: replace answer with fallback and disable references.
        - Otherwise: heuristically toggle `show_references` off for fallbacky replies,
          UNLESS already disabled by open-domain mode.

    Args:
        state: Current agent state with `sanitized_question` and `answer`.

    Returns:
        AgentState: Updated state (possibly modified `answer`, `show_references`).
    """
    is_blocked, fallback_out = guardrails_check_output(
        state["sanitized_question"], state["answer"], logger_info
    )
    if is_blocked:
        state["answer"] = fallback_out or getattr(
            ModelConfig, "BLOCK_MSG", "Sorry, I can’t help with that."
        )
        state["show_references"] = False
        return state

    # If open-domain already hid references, keep it that way.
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


# ======================== Public Builder / API ========================


def get_agent_graph(
    models: Dict[str, Any],
    *,
    retrieval_deps,
    persona: Optional[str] = None,
    base_system_prompt: Optional[str] = None,
) -> Tuple[Any, Callable[..., Dict[str, Any]], Callable[..., Dict[str, Any]]]:
    """Build, compile, and expose the LangGraph for the assistant.

    Graph topology:
        START
          → prepare
          → guardrails_in
            → (if blocked) END
            → supervisor
                ├─ "insurance" → retrieve → maybe_clarify → build_prompt → generate → guardrails_out → END
                ├─ "basic"     → basic → guardrails_out → END
                ├─ "claim"     → claim → guardrails_out → END
                └─ "policy"        → retrieve → maybe_clarify → build_prompt → generate → guardrails_out → END
                └─ "policy_create" → policy_create → guardrails_out → END

    Checkpointing:
        - Uses an in-memory checkpointer (MemorySaver). Your app manages session IDs.

    Args:
        models: Model registry used by nodes (e.g., {"basic": ..., "low_temp": ...}).
        persona: Optional persona string to inject into state.
        base_system_prompt: Optional prompt override. If not provided, `_make_system_prompt()` is used.

    Returns:
        tuple:
            - graph: Compiled LangGraph instance.
            - run_user_message(user_text, *, thread_id, history=None, persona_val=None, base_prompt=None) -> dict
                Runs one user turn. If HITL occurs, the return dict includes a `__interrupt__` payload.
            - resume_with_human_input(thread_id, human_value) -> dict
                Resumes after an interrupt with the user-provided clarification.
    """
    builder = StateGraph(AgentState)

    # Register nodes
    builder.add_node("prepare", n_prepare)
    builder.add_node("guardrails_in", lambda s: n_guardrails_in(s, models))

    # Supervisor + branches
    builder.add_node("supervisor", lambda s: n_supervisor(s, models))
    builder.add_node("basic", lambda s: n_basic(s, models))

    # Policy subgraph
    travel_graph = build_travel_graph()
    builder.add_node("policy_create", make_n_policy(travel_graph))

    # Claims subgraph
    claims_graph = build_claims_graph(retrieval_deps)
    builder.add_node("claim", make_n_claim(claims_graph))

    # RAG pipeline
    builder.add_node("retrieve", lambda s: n_retrieve(s, retrieval_deps))
    builder.add_node("maybe_clarify", lambda s: n_maybe_clarify(s, models))
    builder.add_node("build_prompt", n_build_prompt)
    builder.add_node("generate", lambda s: n_generate(s, models))
    builder.add_node("guardrails_out", n_guardrails_out)

    # Edges
    builder.add_edge(START, "prepare")
    
    def _route_after_prepare(state: AgentState) -> str:
        """Conditional edge after prepare."""
        if state.get("awaiting_policy_create"):
            return "policy_create"
        elif state.get("awaiting_claim"):
            return "claim"
        return "guardrails_in" 

    builder.add_conditional_edges("prepare", _route_after_prepare)

    def _route_after_input(state: AgentState) -> str:
        """Conditional edge after input guardrails."""
        return END if state.get("blocked") else "supervisor"

    builder.add_conditional_edges("guardrails_in", _route_after_input)

    def _route_from_supervisor(state: AgentState) -> str:
        """Conditional edge from supervisor based on `supervisor_direction`."""
        direction = (state.get("supervisor_direction") or "insurance").lower()
        if direction == "basic":
            return "basic"
        if direction == "claim":
            return "claim"
        if direction == "policy":
            return "retrieve"
        if direction == "policy_create":
            return "policy_create" #only subgraph left
        # Default and "insurance"
        return "retrieve"

    builder.add_conditional_edges("supervisor", _route_from_supervisor)

    # RAG path
    builder.add_edge("retrieve", "maybe_clarify")
    builder.add_edge("maybe_clarify", "build_prompt")
    builder.add_edge("build_prompt", "generate")

    # All final nodes → guardrails_out → END
    builder.add_edge("generate", "guardrails_out")
    builder.add_edge("basic", "guardrails_out")
    builder.add_edge("claim", "guardrails_out")
    builder.add_edge("policy_create", END)
    builder.add_edge("guardrails_out", END)

    # Compile with memory-only checkpointer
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
        """Run a single user turn through the graph.

        Handles both normal responses and HITL-triggered interrupts. If interrupted, the
        returned dict includes a `__interrupt__` payload that your UI can display and then
        resume via `resume_with_human_input(...)`.

        Args:
            user_text: Latest user message.
            thread_id: Stable conversation/session identifier (used by the checkpointer).
            history: Chat history in your existing `{"role": "...", "content": "..."}` format.
            persona_val: Optional persona name string for this turn.
            base_prompt: Optional system prompt override for this turn.

        Returns:
            dict: Final state snapshot (may include `answer`, `context_chunks`, `show_references`,
                  or an `__interrupt__` payload for HITL).
        """
        state_in: AgentState = {
            "user_input": str(user_text),
            "history": _normalize_history(history),
            "persona": persona_val or persona,
            "base_system_prompt": base_prompt or base_system_prompt,
            "thread_id": thread_id,  # <<< make the thread id available to subgraphs
        }
        cfg = {"configurable": {"thread_id": thread_id}}
        return graph.invoke(state_in, config=cfg)

    def resume_with_human_input(
        thread_id: str,
        human_value: str,
    ) -> Dict[str, Any]:
        """Resume the graph after a HITL interrupt with user-provided text.

        Args:
            thread_id: The same session identifier used at interrupt time.
            human_value: The clarification text supplied by the user.

        Returns:
            dict: Final state snapshot after resuming (e.g., `answer`, `context_chunks`).
        """
        cfg = {"configurable": {"thread_id": thread_id}}
        return graph.invoke(Command(resume=str(human_value)), config=cfg)

    return graph, run_user_message, resume_with_human_input
