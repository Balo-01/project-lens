# main_agent.py
# LangGraph-based RAG agent for ProjectLens Chatbot
# - Preserves your existing RAG and LLM call logic (retrieve_context, load_policies_for_prompt,
#   build_prompt, process_question, guardrails in/out).
# - Adds a minimal StateGraph with clear nodes and human-in-the-loop via interrupt().
# - Uses ONLY MemorySaver (no SqliteSaver), as requested.
# - Exposes simple helpers to run a user turn and to resume after a human clarification.

from __future__ import annotations

from typing import TypedDict, Optional, List, Dict, Literal, Any, Callable

# LangGraph core
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import MemorySaver

# ----- Your project imports (unchanged) -----
from utils.prompt_utils import (
    RAG_EXTRA_INSTRUCTIONS,
    generate_system_prompt,
    Persona,
    Tone,
    Domain,
)
from utils.policy_setup import policy_prompt_builder
from utils.prompt_builder import build_prompt
from scripts.vector_store.retriever import retrieve_context, load_policies_for_prompt
from utils.chat_utils import (
    process_question,
    _attempt_input_redirect_openai,
    _attempt_input_redirect_langchain,
)
from utils.guardrails_utils import guardrails_check_input, guardrails_check_output
from config.config import ModelConfig, LoggerConfig
from utils.logging_setup import get_loggers

logger_info, logger_error = get_loggers(LoggerConfig())


# ============== Graph State ==============
class AgentState(TypedDict, total=False):
    # input
    user_input: str

    # config
    mode: Literal["RAG", "Basic"]
    persona: Optional[str]
    base_system_prompt: Optional[str]

    # conversation history (your format: list[{"role": "...", "content": "..."}])
    history: List[Dict[str, str]]

    # guardrails (input)
    blocked: bool
    sanitized_question: str

    # retrieval
    context_chunks: List[Dict[str, Any]]
    extra_policy_context: Optional[str]

    # human-in-the-loop
    clarifier_prompt: Optional[str]
    clarification_value: Optional[str]

    # generation
    prompt_to_answer: str
    answer: str

    # UI signal for references
    show_references: bool


# ============== Helpers ==============
def _make_system_prompt(persona: Optional[str]) -> str:
    """
    Build a default system prompt (English) if one is not provided by the app.
    Mirrors your app.py behavior and injects policy text.
    """
    main_prompt = generate_system_prompt(
        persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
        tone=Tone.GENERAL_TONE_PROMPT,
        domain=Domain.INSURANCE_DOMAIN_PROMPT,
    )
    policy_prompt = policy_prompt_builder(
        pdf_paths=["./data/projectlens_master_expanded.pdf"],
        max_pages=None,
        size_cap_mb=80,
        clean=True,
        band_lines=3,
    )
    return main_prompt + "\n\n" + policy_prompt


def _choose_input_redirect_fn() -> Callable[..., str]:
    return (
        _attempt_input_redirect_openai
        if ModelConfig.OPTION == "VANILLA"
        else _attempt_input_redirect_langchain
    )


# ============== Nodes ==============
def n_prepare(state: AgentState) -> AgentState:
    """Ensure a base system prompt exists."""
    if not state.get("base_system_prompt"):
        state["base_system_prompt"] = _make_system_prompt(state.get("persona"))
    return state


def n_guardrails_in(state: AgentState, models: Dict[str, Any]) -> AgentState:
    """
    Run input guardrails. If blocked, return sanitized message as the final answer
    and end the flow early.
    """
    question = state["user_input"]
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
        # Mirror app.py behavior: if blocked, reply with sanitized output
        state["answer"] = state["sanitized_question"]
        state["show_references"] = False
    return state


def n_retrieve(state: AgentState) -> AgentState:
    """
    Run your existing RAG retrieval functions.
    """
    q = state["sanitized_question"]
    state["context_chunks"] = retrieve_context(q) or []
    state["extra_policy_context"] = load_policies_for_prompt() or ""
    return state


def n_maybe_clarify(state: AgentState, models: Dict[str, Any]) -> AgentState:
    """
    Minimal human-in-the-loop:
    - If retrieval returned no chunks, ask for one short clarification.
    - Use interrupt(...) to pause and wait for human input.
    - On resume, re-run retrieval with the added clarification.
    """
    if state.get("context_chunks"):
        return state

    clarifier_sys = (
        "You are an assistant that asks for exactly one short clarification needed "
        "to correctly answer an insurance-related question. If the question is too "
        "vague or missing key entities/dates/policy details, ask for them clearly "
        "in <= 20 words."
    )
    # Reuse your existing model pipeline to generate the clarifier question.
    clarifier = process_question(
        state["sanitized_question"],
        models,
        clarifier_sys,
        state.get("history", []),
    )
    state["clarifier_prompt"] = clarifier

    # Pause the graph and surface a payload your UI can display.
    value = interrupt(
        {
            "type": "clarification",
            "question": clarifier,
            "reason": "No relevant passages were found in internal documentation.",
        }
    )

    # When resumed, attach the human clarification and retry retrieval.
    state["clarification_value"] = value if isinstance(value, str) else str(value)
    state["sanitized_question"] = (
        state["sanitized_question"]
        + "\n\nUser clarification: "
        + state["clarification_value"]
    )
    state["context_chunks"] = retrieve_context(state["sanitized_question"]) or []
    state["extra_policy_context"] = load_policies_for_prompt() or ""
    return state


def n_build_prompt(state: AgentState) -> AgentState:
    """Assemble the final prompt according to mode."""
    base_prompt = state.get("base_system_prompt") or ""
    mode = state.get("mode", "RAG")
    question = state["sanitized_question"]
    extra_policy = state.get("extra_policy_context") or ""

    if mode == "RAG":
        rag_system_prompt = base_prompt + "\n\n" + RAG_EXTRA_INSTRUCTIONS
        only_text_chunks = [
            c.get("content", "") for c in state.get("context_chunks", [])
        ]
        if extra_policy:
            only_text_chunks.append(extra_policy)  # inject full policy context
        state["prompt_to_answer"] = build_prompt(
            only_text_chunks,
            question,
            rag_system_prompt,
        )
    else:
        # Basic mode: simple prompt + policies injected
        state["prompt_to_answer"] = base_prompt + "\n\n" + extra_policy

    return state


def n_generate(state: AgentState, models: Dict[str, Any]) -> AgentState:
    """
    Call your LLM path exactly as in app.py via process_question(...).
    """
    reply = process_question(
        state["sanitized_question"],
        models,
        state["prompt_to_answer"],
        state.get("history", []),
    )
    state["answer"] = reply
    return state


def n_guardrails_out(state: AgentState) -> AgentState:
    """
    Output guardrails and reference visibility logic.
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


# ============== Public Builder / API ==============
def get_agent_graph(
    models: Dict[str, Any],
    *,
    mode: Literal["RAG", "Basic"] = "RAG",
    persona: Optional[str] = None,
    base_system_prompt: Optional[str] = None,
):
    """
    Build and compile the LangGraph workflow using an in-memory checkpointer.
    """
    builder = StateGraph(AgentState)

    # Register nodes
    builder.add_node("prepare", n_prepare)
    builder.add_node("guardrails_in", lambda s: n_guardrails_in(s, models))
    builder.add_node("retrieve", n_retrieve)
    builder.add_node("maybe_clarify", lambda s: n_maybe_clarify(s, models))
    builder.add_node("build_prompt", n_build_prompt)
    builder.add_node("generate", lambda s: n_generate(s, models))
    builder.add_node("guardrails_out", n_guardrails_out)

    # Edges
    builder.add_edge(START, "prepare")
    builder.add_edge("prepare", "guardrails_in")

    def _route_after_input(state: AgentState) -> str:
        # If input was blocked, we already set `answer` -> go to END.
        return END if state.get("blocked") else "retrieve"

    builder.add_conditional_edges("guardrails_in", _route_after_input)
    builder.add_edge("retrieve", "maybe_clarify")
    builder.add_edge("maybe_clarify", "build_prompt")
    builder.add_edge("build_prompt", "generate")
    builder.add_edge("generate", "guardrails_out")
    builder.add_edge("guardrails_out", END)

    # Memory-only checkpointer (no SqliteSaver).
    checkpointer = MemorySaver()

    graph = builder.compile(checkpointer=checkpointer)

    # Convenience wrappers for app.py
    def run_user_message(
        user_text: str,
        *,
        thread_id: str,
        history: Optional[List[Dict[str, str]]] = None,
        persona_val: Optional[str] = None,
        mode_val: Optional[Literal["RAG", "Basic"]] = None,
        base_prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Run a single user turn. If the graph interrupts, the result will include a
        special '__interrupt__' envelope (depending on LangGraph version).
        """
        state_in: AgentState = {
            "user_input": user_text,
            "history": history or [],
            "mode": mode_val or mode,
            "persona": persona_val or persona,
            "base_system_prompt": base_prompt or base_system_prompt,
        }
        cfg = {"configurable": {"thread_id": thread_id}}
        return graph.invoke(state_in, config=cfg)

    def resume_with_human_input(
        thread_id: str,
        human_value: str,
    ) -> Dict[str, Any]:
        """
        Resume the graph after an interrupt by injecting the human-provided value.
        """
        cfg = {"configurable": {"thread_id": thread_id}}
        return graph.invoke(Command(resume=human_value), config=cfg)

    return graph, run_user_message, resume_with_human_input


# ============== Minimal integration example for app.py ==============
"""
# In app.py, AFTER models are initialized and you built st.session_state.system_prompt:

from main_agent import get_agent_graph

graph, run_step, resume_step = get_agent_graph(
    models=st.session_state.models,
    mode=st.session_state.mode,                        # "RAG" or "Basic"
    persona=st.session_state.persona,                  # optional
    base_system_prompt=st.session_state.system_prompt  # keep your existing prompt
)

# 1) Handling a new user message:
result = run_step(
    st.session_state.last_user_message,
    thread_id=st.session_state.session_id,
    history=st.session_state.messages,
)

# If an interrupt occurs, show the clarifying question and wait for user input:
if "__interrupt__" in result:
    intr = result["__interrupt__"][0]           # first interrupt envelope
    clar_q = intr.value.get("question", "Could you clarify?")
    st.session_state.pending_interrupt = True
    st.session_state.pending_thread_id = st.session_state.session_id
    st.session_state.pending_question = clar_q
    # Render clar_q in UI and collect user's clarification.
    # When the user submits the clarification:
    #   resume_result = resume_step(
    #       thread_id=st.session_state.pending_thread_id,
    #       human_value=<user_clarification_text>
    #   )
    # Then use resume_result like below to display answer + references.

# 2) When there is no interrupt (or after resume):
reply = result.get("answer", "")
if result.get("show_references") and result.get("context_chunks"):
    coverage_answer_builder(
        query=st.session_state.last_user_message or "",
        retrieved_chunks=result["context_chunks"],
        persona=st.session_state.persona,
    )
"""
