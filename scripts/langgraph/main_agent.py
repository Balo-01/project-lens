from __future__ import annotations

from typing import TypedDict, Optional, List, Dict, Literal, Any, Callable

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
    """
    Typed structure persisted between LangGraph nodes.

    Keys:
        user_input (str): Latest user message.
        persona (Optional[str]): Persona identifier (string value).
        base_system_prompt (Optional[str]): Full system prompt used for generation.
        history (List[Dict[str, str]]): Conversation history in {"role","content"} format.
        blocked (bool): Input guardrail decision.
        sanitized_question (str): The sanitized/normalized version of the user question.
        context_chunks (List[Dict[str, Any]]): Retrieved, schema-safe chunks for RAG.
        extra_policy_context (Optional[str]): Additional policy context text.
        clarifier_prompt (Optional[str]): Auto-generated clarifier question for HITL.
        clarification_value (Optional[str]): User’s clarification captured on resume.
        prompt_to_answer (str): Final prompt passed to the model.
        answer (str): Generated assistant reply.
        show_references (bool): Whether UI should display RAG references.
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


# ============== RAG Chunk Schema (JSON-safe) ==============
class ChunkDict(TypedDict, total=False):
    """
    Minimal, JSON/msgpack-safe representation of a retrieved chunk.

    Keys:
        content (str): Text content of the chunk.
        source (Optional[str]): Document/source identifier (e.g., path or title).
        page (Optional[int]): Page number if available.
        score (Optional[float]): Retrieval score (cast to float).
    """

    content: str
    source: Optional[str]
    page: Optional[int]
    score: Optional[float]


def _pack_chunk(c: Dict[str, Any]) -> ChunkDict:
    """
    Convert a raw retriever chunk into a compact, serializable `ChunkDict`.

    Args:
        c (Dict[str, Any]): Raw chunk from `retrieve_context(...)`.

    Returns:
        ChunkDict: Safe, minimal dict used by the graph and UI.
    """
    md = c.get("metadata") or {}
    source = md.get("source")
    page = md.get("page")
    score = c.get("score")

    return {
        "content": str(c.get("content", "")),
        "source": str(source) if source is not None else None,
        "page": (
            int(page)
            if isinstance(page, (int, float))
            else (int(page) if page is not None and str(page).isdigit() else None)
        ),
        "score": (
            float(score)
            if isinstance(score, (int, float))
            else (float(score) if score is not None else None)
        ),
    }


def _pack_chunks(chunks: List[Dict[str, Any]]) -> List[ChunkDict]:
    """
    Map a list of raw chunks to a list of `ChunkDict`, ensuring msgpack safety.

    Args:
        chunks (List[Dict[str, Any]]): Raw chunks list.

    Returns:
        List[ChunkDict]: Serialized and normalized chunk list.
    """
    return [_pack_chunk(c) for c in chunks]


def _normalize_history(hist: Optional[List[Dict[str, Any]]]) -> List[Dict[str, str]]:
    """
    Ensure chat history is a list of tiny dicts with string `role` and `content`.

    Args:
        hist (Optional[List[Dict[str, Any]]]): Potentially mixed-type history.

    Returns:
        List[Dict[str, str]]: Cleaned history suitable for serialization and prompts.
    """
    if not hist:
        return []
    out: List[Dict[str, str]] = []
    for m in hist:
        role = str(m.get("role", "user"))
        content = str(m.get("content", ""))
        out.append({"role": role, "content": content})
    return out


# ============== Helpers ==============
def _make_system_prompt() -> str:
    """
    Build the base system prompt used by the agent.

    Returns:
        str: The final system prompt string combining persona/tone/domain
        guidance and the extracted policy text.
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
    """
    Choose the input-redirect helper used by guardrails to probe the model.

    Returns:
        Callable[..., str]: A callable that accepts `(model, system_prompt, user_text, logger)`
        and returns a model-computed string used by the input guardrails.
    """
    return (
        _attempt_input_redirect_openai
        if ModelConfig.OPTION == "VANILLA"
        else _attempt_input_redirect_langchain
    )


# ============== Nodes ==============
def n_prepare(state: AgentState) -> AgentState:
    """
    Ensure the state contains a base system prompt.

    If `state['base_system_prompt']` is missing, this function builds one
    using `_make_system_prompt()` and stores it back into the state.

    Args:
        state (AgentState): The mutable graph state.

    Returns:
        AgentState: The updated state with `base_system_prompt` guaranteed.
    """
    if not state.get("base_system_prompt"):
        state["base_system_prompt"] = _make_system_prompt()
    return state


def n_guardrails_in(state: AgentState, models: Dict[str, Any]) -> AgentState:
    """
    Run input guardrails and optionally short-circuit the flow.

    This step:
      1) Uses input guardrails (`guardrails_check_input`) to validate/sanitize the
         incoming user question.
      2) Stores the sanitized question in `state['sanitized_question']`.
      3) If blocked, sets `state['answer']` to the sanitized content, disables
         references with `state['show_references'] = False`, and leaves the flow
         (the routing logic will send the graph to END).

    Args:
        state (AgentState): The mutable graph state containing at least `user_input`
            and optionally `base_system_prompt`.
        models (Dict[str, Any]): The model registry used to perform the light probe
            for guardrails (e.g., `models['basic']`).

    Returns:
        AgentState: The updated state with guardrail results (`blocked`, `sanitized_question`,
        and possibly `answer` and `show_references`).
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


def n_retrieve(state: AgentState) -> AgentState:
    """
    Retrieve context from internal knowledge sources.

    This node uses the existing project retrieval utilities to:
      - Fetch relevant chunks via `retrieve_context(...)` based on
        `state['sanitized_question']`.
      - Load any static policy context via `load_policies_for_prompt(...)`.

    Args:
        state (AgentState): The mutable graph state that already includes
            `sanitized_question`.

    Returns:
        AgentState: The updated state with `context_chunks` and `extra_policy_context`
        set (empty values if nothing is found). Chunks are normalized to a safe schema.
    """
    q = state["sanitized_question"]
    raw_chunks = retrieve_context(q) or []
    state["context_chunks"] = _pack_chunks(raw_chunks)  # JSON-safe chunks
    state["extra_policy_context"] = load_policies_for_prompt() or ""
    return state


def n_maybe_clarify(state: AgentState, models: Dict[str, Any]) -> AgentState:
    """
    Optionally trigger a human-in-the-loop clarification if no context was found.

    Behavior:
      - If `context_chunks` is empty, generate a single concise clarifying question
        using the existing model pipeline (`process_question` with a short system prompt).
      - Call `interrupt({...})` to pause the graph and surface the clarifying question
        to the UI.
      - When the graph is resumed with `Command(resume=<text>)`, append the provided
        clarification to the sanitized question, then re-run retrieval.

    Args:
        state (AgentState): The mutable graph state with `sanitized_question`
            and (possibly empty) `context_chunks`.
        models (Dict[str, Any]): The model registry used to generate the clarifier prompt.

    Returns:
        AgentState: The updated state. Before the interrupt, it contains `clarifier_prompt`.
        After resume, it includes `clarification_value`, updated `sanitized_question`,
        and refreshed `context_chunks` / `extra_policy_context`.
    """
    if state.get("context_chunks"):
        return state

    clarifier_sys = (
        "You are an assistant that asks for exactly one short clarification needed "
        "to correctly answer an insurance-related question. If the question is too "
        "vague or missing key entities/dates/policy details, ask for them clearly "
        "in <= 20 words."
    )

    clarifier = process_question(
        state["sanitized_question"],
        models,
        clarifier_sys,
        state.get("history", []),
    )
    state["clarifier_prompt"] = clarifier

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
    raw_chunks = retrieve_context(state["sanitized_question"]) or []
    state["context_chunks"] = _pack_chunks(raw_chunks)  # JSON-safe chunks
    state["extra_policy_context"] = load_policies_for_prompt() or ""
    return state


def n_build_prompt(state: AgentState) -> AgentState:
    """
    Assemble the model prompt.

    - Compose a system prompt from `base_system_prompt` + `RAG_EXTRA_INSTRUCTIONS`.
    - Build the final prompt with `build_prompt(...)`, mixing retrieved chunks
      and the extra policy context.

    Args:
        state (AgentState): The mutable graph state that must contain
            `base_system_prompt`, `sanitized_question`, and optionally
            `context_chunks` / `extra_policy_context`.

    Returns:
        AgentState: The updated state with `prompt_to_answer` set.
    """
    base_prompt = state.get("base_system_prompt") or ""
    question = state["sanitized_question"]
    extra_policy = state.get("extra_policy_context") or ""

    rag_system_prompt = base_prompt + "\n\n" + RAG_EXTRA_INSTRUCTIONS
    only_text_chunks = [c.get("content", "") for c in state.get("context_chunks", [])]
    if extra_policy:
        only_text_chunks.append(extra_policy)  # inject full policy context
    state["prompt_to_answer"] = build_prompt(
        only_text_chunks,
        question,
        rag_system_prompt,
    )

    return state


def n_generate(state: AgentState, models: Dict[str, Any]) -> AgentState:
    """
    Generate the final answer using the existing model call path.

    This node calls `process_question(...)` with:
      - `sanitized_question`
      - the compiled `prompt_to_answer`
      - the conversation `history`

    Args:
        state (AgentState): The mutable graph state containing `prompt_to_answer`,
            `sanitized_question`, and optionally `history`.
        models (Dict[str, Any]): The model registry used by `process_question(...)`.

    Returns:
        AgentState: The updated state with the generated `answer`.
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
    Apply output guardrails and decide whether to show references.

    Steps:
      1) Run `guardrails_check_output(...)`. If blocked, replace `answer` with a fallback
         and turn off references.
      2) Otherwise, detect common fallback phrases in the answer to decide if references
         should be displayed (sets `show_references` accordingly).

    Args:
        state (AgentState): The mutable graph state with `sanitized_question` and `answer`.

    Returns:
        AgentState: The updated state, possibly with a sanitized fallback `answer` and
        `show_references` boolean.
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
    persona: Optional[str] = None,
    base_system_prompt: Optional[str] = None,
):
    """
    Build and compile the LangGraph workflow (MemorySaver checkpointer).

    The graph contains the following nodes:
      - `prepare` → ensure a base system prompt.
      - `guardrails_in` → run input guardrails; may short-circuit on block.
      - `retrieve` → run RAG retrieval.
      - `maybe_clarify` → ask for one clarification if no context; uses `interrupt(...)`.
      - `build_prompt` → assemble the final LLM prompt (RAG flow).
      - `generate` → call the LLM via `process_question(...)`.
      - `guardrails_out` → output guardrails + reference visibility.

    Args:
        models (Dict[str, Any]): The model registry used by various nodes.
        persona (Optional[str], optional): Persona identifier propagated into state. Defaults to None.
        base_system_prompt (Optional[str], optional): If provided, overrides the internally built prompt.

    Returns:
        tuple: `(graph, run_user_message, resume_with_human_input)` where:
            - `graph`: The compiled LangGraph.
            - `run_user_message(user_text, thread_id, history, persona_val, base_prompt) -> dict`:
                Runs a standard user turn and returns the resulting state dict. If the
                flow is interrupted, a special `__interrupt__` payload is included.
            - `resume_with_human_input(thread_id, human_value) -> dict`:
                Resumes from an `interrupt(...)` by injecting the human-provided value.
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
        """
        Decide the next step after input guardrails.

        If the input was blocked (`state['blocked']` is truthy), the graph
        should end immediately; otherwise proceed to retrieval.

        Args:
            state (AgentState): The current mutable graph state.

        Returns:
            str: `END` when blocked; `"retrieve"` otherwise.
        """
        # If input was blocked, we already set `answer` -> go to END.
        return END if state.get("blocked") else "retrieve"

    builder.add_conditional_edges("guardrails_in", _route_after_input)
    builder.add_edge("retrieve", "maybe_clarify")
    builder.add_edge("maybe_clarify", "build_prompt")
    builder.add_edge("build_prompt", "generate")
    builder.add_edge("generate", "guardrails_out")
    builder.add_edge("guardrails_out", END)

    # Memory-only checkpointer (no SQLite).
    checkpointer = MemorySaver()

    graph = builder.compile(checkpointer=checkpointer)

    # Convenience wrappers for app.py
    def run_user_message(
        user_text: str,
        *,
        thread_id: str,
        history: Optional[List[Dict[str, Any]]] = None,
        persona_val: Optional[str] = None,
        base_prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Run a single user turn through the graph.

        If the graph triggers a human-in-the-loop clarification, the returned
        dict includes a special `__interrupt__` entry that the UI can render
        and then resume later via `resume_with_human_input(...)`.

        Args:
            user_text (str): The latest user message to process.
            thread_id (str): A stable conversation/session identifier used by the checkpointer.
            history (Optional[List[Dict[str, Any]]], optional): Chat history in your existing
                `{"role": "...", "content": "..."}` format. Defaults to None.
            persona_val (Optional[str], optional): Persona to inject into state for this turn.
            base_prompt (Optional[str], optional): Prompt override for this turn.

        Returns:
            Dict[str, Any]: The resulting state dict (e.g., `answer`, `context_chunks`,
            `show_references`, and possibly `__interrupt__`).
        """
        state_in: AgentState = {
            "user_input": str(user_text),
            "history": _normalize_history(history),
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
        Resume the graph after a human-in-the-loop interrupt.

        This injects the human response (`human_value`) that answers the clarifying
        question raised by `interrupt(...)`, allowing the graph to continue.

        Args:
            thread_id (str): The same conversation/session identifier used at interrupt time.
            human_value (str): The clarification text provided by the user.

        Returns:
            Dict[str, Any]: The resulting state dict after resuming (e.g., `answer`,
            `context_chunks`, `show_references`).
        """
        cfg = {"configurable": {"thread_id": thread_id}}
        return graph.invoke(Command(resume=str(human_value)), config=cfg)

    return graph, run_user_message, resume_with_human_input
