############################################################
# Imports #
############################################################

import streamlit as st
import uuid
from pathlib import Path
import base64

from config.config import LowTempModelConfig, LoggerConfig, ModelConfig
from config.paths import POLICY_SOURCE_PDF
from config.settings import load_settings
from services.llm_service import setup_llm_service

from scripts.backend import save_message, load_history, setup_history_backend
from scripts.vector_store.search import EntityProcessor, DocumentSearcher
from scripts.vector_store.database import Database
from scripts.vector_store.document_repository import DocumentsRepository
from scripts.vector_store.retriever import RetrievalDeps, retrieve_context
from scripts.langgraph.main_agent import get_agent_graph
from scripts.langgraph.travel_claims_agent.helpers import configure_claims_agent

from utils.persona_change_checker import check_persona_change
from utils.guardrails_utils import guardrails_check_input, guardrails_check_output
from utils.policy_setup import policy_prompt_builder
from utils.prompt_builder import build_prompt
from utils.logging_setup import get_loggers
from utils.chat_utils import (
    _attempt_input_redirect_openai,
    _attempt_input_redirect_langchain,
    init_chatbot,
    process_question,
    answer_question,
)
from utils.openai_monitor import (
    instrument_openai_client,
    TelemetryContext,
    start_conversation,
    log_user_message,
    bind_telemetry_context,
    setup_openai_monitor,
)

from utils.prompt_utils import (
    Persona,
    GREETING_MESSAGES,
    generate_system_prompt,
    Tone,
    Domain,
    PERSONA_WELCOME,
    PERSONA_CHANGING_MESSAGES,
    RAG_EXTRA_INSTRUCTIONS,
)

from components.log_container import render_log_container
from components.coverage_answer import coverage_answer_builder


def _get_module_loggers():
    return get_loggers(LoggerConfig())


def bootstrap_application():
    settings = load_settings()
    setup_openai_monitor()
    setup_llm_service(settings)
    setup_history_backend()
    Database.configure(settings.database)
    configure_claims_agent(settings)
    return settings


settings = bootstrap_application()


############################################################
# Page Configuration #
############################################################

st.set_page_config(page_title="Chatbot")
st.title("ProjectLens Chatbot")

############################################################
# Session State Initialization #
############################################################

def build_telemetry_context() -> TelemetryContext:
    return TelemetryContext(
        conversation_id=st.session_state.session_id,
        session_id=st.session_state.session_id,
        persona=st.session_state.persona,
        mode=st.session_state.mode,
    )


if "mode" not in st.session_state:
    st.session_state.mode = "Basic"

if "mode_locked" not in st.session_state:
    st.session_state.mode_locked = False

if "persona" not in st.session_state:
    st.session_state.persona = None

if "openai_instrumented" not in st.session_state:
    instrument_openai_client()
    st.session_state.openai_instrumented = True

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
    start_conversation(
        TelemetryContext(
            conversation_id=st.session_state.session_id,
            session_id=st.session_state.session_id,
            persona=st.session_state.persona,
            mode=st.session_state.mode,
        )
    )


if "system_prompt" not in st.session_state:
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
    st.session_state.system_prompt = main_prompt + "\n\n" + policy_prompt

if "messages_loaded" not in st.session_state:
    history = load_history(st.session_state.session_id)
    st.session_state.messages = history or []
    st.session_state.messages_loaded = True

if "models" not in st.session_state:
    init_chatbot(place="basic", api_key=settings.openai.api_key)
    init_chatbot(
        mcnf=LowTempModelConfig(),
        place="low_temp",
        api_key=settings.openai.api_key,
    )


if "ner_model" not in st.session_state:
    st.session_state.ner_model = None

if "disabled" not in st.session_state:
    st.session_state.disabled = False

if "retrieval_deps" not in st.session_state:
    st.session_state.retrieval_deps = None

if "last_user_message" not in st.session_state:
    st.session_state.last_user_message = None

if "entities" not in st.session_state:
    st.session_state.entities = []

if "rag_ready" not in st.session_state:
    st.session_state.rag_ready = False

# --- LangGraph interrupt/resume session flags ---
if "pending_interrupt" not in st.session_state:
    st.session_state.pending_interrupt = False
if "pending_question" not in st.session_state:
    st.session_state.pending_question = None
if "use_resume" not in st.session_state:
    st.session_state.use_resume = False

# --- Persist the compiled LangGraph + helpers across reruns ---
#
if "lg_graph" not in st.session_state:
    st.session_state.lg_graph = None
if "lg_run_step" not in st.session_state:
    st.session_state.lg_run_step = None
if "lg_resume_step" not in st.session_state:
    st.session_state.lg_resume_step = None

############################################################
# Default Assistant Welcome Message #
############################################################

if len(st.session_state.messages) == 0:
    welcome = {"role": "assistant", "content": PERSONA_WELCOME}
    st.session_state.messages.append(welcome)
    save_message(st.session_state.session_id, "assistant", welcome["content"])

############################################################
# Chat History Display #
############################################################

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"], unsafe_allow_html=True)

# If last message was RAG response → re-display references
# --- Re-display references only if last reply was valid RAG answer ---
if (
    (st.session_state.mode == "RAG" or st.session_state.mode == "Agentic")
    and st.session_state.messages
    and st.session_state.messages[-1]["role"] == "assistant"
    and "last_context" in st.session_state
    and not st.session_state.get("skip_references", False)
):
    last_reply = st.session_state.messages[-1]["content"].lower()
    skip_phrases = [
        "[fallback]",
        "i can only assist",
        "cannot answer",
        "not related to insurance",
        "outside insurance",
        "not fully certain",
        "please escalate this to human review",
    ]
    if not any(x in last_reply for x in skip_phrases):
        coverage_answer_builder(
            query=st.session_state.last_user_message or "",
            retrieved_chunks=st.session_state.last_context,
            persona=st.session_state.persona,
        )


############################################################
# Persona Configuration #
############################################################

PERSONA_CONFIG = {
    Persona.POLICYHOLDER: {
        "label": "Policyholder",
        "tone": Tone.POLICYHOLDER_USER_TONE,
        "greeting": GREETING_MESSAGES[Persona.POLICYHOLDER],
        "changing": PERSONA_CHANGING_MESSAGES[Persona.POLICYHOLDER],
    },
    Persona.PROSPECT: {
        "label": "Prospect",
        "tone": Tone.PROSPECT_USER_TONE,
        "greeting": GREETING_MESSAGES[Persona.PROSPECT],
        "changing": PERSONA_CHANGING_MESSAGES[Persona.PROSPECT],
    },
    Persona.BROKER: {
        "label": "Broker",
        "tone": Tone.BROKER_USER_TONE,
        "greeting": GREETING_MESSAGES[Persona.BROKER],
        "changing": PERSONA_CHANGING_MESSAGES[Persona.BROKER],
    },
}


def _ensure_retrieval_ready() -> None:
    """
    Ensure RAG/Agentic retrieval dependencies exist in session state.
    This prevents mode-switch timing issues where Agentic runs before deps are built.
    """
    if st.session_state.get("rag_repo") is None:
        st.session_state.rag_repo = DocumentsRepository()
    if st.session_state.get("searcher") is None:
        st.session_state.searcher = DocumentSearcher(st.session_state.rag_repo)
    if st.session_state.ner_model is None:
        st.session_state.ner_model = EntityProcessor()
    if st.session_state.retrieval_deps is None:
        st.session_state.retrieval_deps = RetrievalDeps(
            ner_model=st.session_state.ner_model,
            rerank_model=st.session_state.models.get("low_temp"),
            searcher=st.session_state.searcher,
        )
    st.session_state.rag_ready = True


def _ensure_agent_graph_ready() -> None:
    """
    Ensure Agentic graph helpers are built before invocation.
    """
    if st.session_state.retrieval_deps is None:
        return

    if (
        st.session_state.lg_graph is None
        or st.session_state.lg_run_step is None
        or st.session_state.lg_resume_step is None
    ):
        g, run_step, resume_step = get_agent_graph(
            models=st.session_state.models,
            retrieval_deps=st.session_state.retrieval_deps,
            persona=st.session_state.persona,
            base_system_prompt=st.session_state.system_prompt,
        )
        st.session_state.lg_graph = g
        st.session_state.lg_run_step = run_step
        st.session_state.lg_resume_step = resume_step



# Eagerly ensure deps/helpers when reopening an existing Agentic/RAG session.
if st.session_state.mode in ("RAG", "Agentic"):
    _ensure_retrieval_ready()
if st.session_state.mode == "Agentic":
    _ensure_agent_graph_ready()


def set_persona(persona) -> None:
    st.session_state.persona = persona.value
    st.session_state.system_prompt = generate_system_prompt(
        persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
        tone=PERSONA_CONFIG[persona]["tone"],
        domain=Domain.INSURANCE_DOMAIN_PROMPT,
    )


def mode_change_callback():
    # change the mode in the session state to the selected radio button value
    st.session_state.mode = st.session_state.radio_mode

    if st.session_state.mode in ("RAG", "Agentic"):
        _ensure_retrieval_ready()
    if st.session_state.mode == "Agentic":
        _ensure_agent_graph_ready()


############################################################
# Persona Selection UI #
############################################################

if st.session_state.persona is None:
    cols = st.columns([1, 2, 2, 2, 1])
    for idx, persona in enumerate(PERSONA_CONFIG.keys(), start=1):
        with cols[idx]:
            if st.button(PERSONA_CONFIG[persona]["label"]):
                set_persona(persona)
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": PERSONA_CONFIG[persona]["greeting"],
                    }
                )
                st.rerun()
else:
    st.caption(f"Active persona: **{st.session_state.persona}**")
    st.caption(f"Mode: **{st.session_state.mode}**")
    if st.session_state.entities:
        st.caption(
            f"Used entities for exact match: {', '.join(st.session_state.entities)}"
        )

############################################################
# Input Handling #
############################################################

if st.session_state.get("new_session_started"):
    st.success("✅ New conversation started.")
    del st.session_state["new_session_started"]

if st.session_state.persona is None:
    st.chat_input("Please select a persona above to start chatting.", disabled=True)
elif not st.session_state.disabled:
    prompt = st.chat_input("Type your message...", disabled=False)
    if prompt:
        ctx = build_telemetry_context()
        log_user_message(ctx, prompt)

        st.session_state.messages.append({"role": "user", "content": prompt})
        save_message(st.session_state.session_id, "user", prompt)

        # If we are answering a clarification, use resume mode.
        if st.session_state.pending_interrupt:
            st.session_state.use_resume = True
        else:
            st.session_state.use_resume = False

        st.session_state.last_user_message = prompt
        st.session_state.disabled = True
        if not st.session_state.mode_locked:
            st.session_state.mode_locked = True
        st.rerun()
else:
    st.chat_input("Processing your message, please wait...", disabled=True)

############################################################
# Process Message #
############################################################

if st.session_state.disabled and st.session_state.last_user_message:
    persona_value_map = {p.value: p for p in PERSONA_CONFIG}
    persona_obj = persona_value_map.get(st.session_state.persona)

    if persona_obj:
        base_prompt = generate_system_prompt(
            persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
            tone=PERSONA_CONFIG[persona_obj]["tone"],
            domain=Domain.INSURANCE_DOMAIN_PROMPT,
        )
    else:
        base_prompt = st.session_state.system_prompt

    with st.chat_message("assistant"):
        container = st.empty()
        telemetry_ctx = build_telemetry_context()

        st.session_state.entities = []
        st.session_state.pop("last_context", None)

        with bind_telemetry_context(telemetry_ctx):
            with st.spinner("Thinking..."):
                if st.session_state.mode == "Agentic":
                    _ensure_retrieval_ready()
                    _ensure_agent_graph_ready()

                    if not callable(st.session_state.lg_run_step):
                        raise RuntimeError(
                            "Agentic runner is not initialized. Please switch mode to Basic and back to Agentic."
                        )
                    # ---- Run or Resume using persisted helpers ----
                    if st.session_state.use_resume and st.session_state.pending_interrupt:
                        result = st.session_state.lg_resume_step(
                            thread_id=st.session_state.session_id,
                            human_value=st.session_state.last_user_message,
                        )
                        # Clear interrupt flags now that we resumed
                        st.session_state.pending_interrupt = False
                        st.session_state.pending_question = None
                        st.session_state.use_resume = False
                    else:
                        result = st.session_state.lg_run_step(
                            st.session_state.last_user_message,
                            thread_id=st.session_state.session_id,
                            history=st.session_state.messages,
                            persona_val=st.session_state.persona,
                            base_prompt=base_prompt or st.session_state.system_prompt,
                        )

                    # ---- Handle interrupt (clarification) ----
                    interrupts = result.get("__interrupt__") or []
                    if interrupts:
                        intr = interrupts[0]
                        clar_q = intr.value.get(
                            "question", "Could you clarify your question?"
                        )
                        container.markdown(clar_q, unsafe_allow_html=True)

                        st.session_state.messages.append(
                            {"role": "assistant", "content": clar_q}
                        )
                        save_message(st.session_state.session_id, "assistant", clar_q)

                        st.session_state.pending_interrupt = True
                        st.session_state.pending_question = clar_q

                        st.session_state["skip_references"] = True
                        st.session_state.disabled = False
                        st.session_state.last_user_message = None
                        st.rerun()

                    # ---- Normal answer path ----
                    reply = result.get("answer", "")

                    pdf_path = result.get("policy_pdf_path")

                    if pdf_path:
                        fname = Path(pdf_path).name
                        with open(pdf_path, "rb") as f:
                            b64 = base64.b64encode(f.read()).decode("utf-8")
                        reply += (
                            f'\n\n<a href="data:application/pdf;base64,{b64}" '
                            f'download="{fname}">Click to download your generated travel policy PDF: ({fname})</a>'
                        )

                    if result.get("context_chunks"):
                        st.session_state.last_context = result["context_chunks"]

                    st.session_state["skip_references"] = not result.get(
                        "show_references", False
                    )

                    if result.get("show_references") and result.get("context_chunks"):
                        coverage_answer_builder(
                            query=st.session_state.last_user_message or "",
                            retrieved_chunks=result["context_chunks"],
                            persona=st.session_state.persona,
                        )
                else:
                    # Familiar flow for Basic and RAG modes

                    if ModelConfig.OPTION == "VANILLA":
                        input_redirect_function = _attempt_input_redirect_openai
                    else:
                        input_redirect_function = _attempt_input_redirect_langchain

                    question = st.session_state.last_user_message
                    logger_info, logger_error = _get_module_loggers()

                    blocked, fallback_or_redirect = guardrails_check_input(
                        question,
                        logger_info,
                        lambda: input_redirect_function(
                            st.session_state.models.get("basic"),
                            base_prompt,
                            question,
                            logger_info,
                        ),
                        ModelConfig,
                    )

                    if blocked:
                        reply = fallback_or_redirect or getattr(ModelConfig, "BLOCK_MSG", "Sorry, I can’t help with that.")

                    else:
                        # --- Check if user requested persona change ---
                        persona_decision = check_persona_change(
                            model=st.session_state.models.get("low_temp"),
                            user_text=st.session_state.last_user_message,
                            messages=st.session_state.messages,
                            answer_function=answer_question,
                        )
                        if str(persona_decision).upper().startswith("YES:"):
                            # handled by existing persona switch logic
                            ...

                        context_chunks = []

                        # --- Retrieve RAG context only in RAG mode ---
                        if st.session_state.mode == "RAG":
                            if st.session_state.ner_model is not None:
                                ner_result = (
                                    st.session_state.ner_model.retrieve_and_mask_entities(
                                        st.session_state.last_user_message
                                    )
                                )
                                st.session_state.entities = [
                                    e["text"] for e in ner_result["entities"]
                                ]

                            context_chunks = retrieve_context(
                                st.session_state.last_user_message,
                                st.session_state.retrieval_deps,
                            )
                            st.session_state.last_context = context_chunks

                            rag_system_prompt = (
                                base_prompt + "\n\n" + RAG_EXTRA_INSTRUCTIONS
                            )
                            only_text_chunks = [c["content"] for c in context_chunks]

                            prompt_to_answer = build_prompt(
                                only_text_chunks,
                                st.session_state.last_user_message,
                                rag_system_prompt,
                            )
                        else:
                            prompt_to_answer = base_prompt

                        # --- Query LLM and generate reply ---
                        reply = process_question(
                            st.session_state.last_user_message,
                            st.session_state.models,
                            prompt_to_answer,
                            st.session_state.messages,
                        )

                        is_blocked, fallback_out = guardrails_check_output(
                            question, reply, logger_info
                        )

                        if is_blocked:
                            reply = fallback_out or getattr(
                                ModelConfig, "BLOCK_MSG", "Sorry, I can’t help with that."
                            )
                        else:
                            # --- Normalize reply for keyword detection ---
                            normalized_reply = " ".join(reply.lower().split())

                            # --- Detect fallback / uncertainty messages ---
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

                            # --- Handle fallback or uncertain responses ---
                            if any(x in normalized_reply for x in fallback_phrases):
                                # Store flag to skip reference redraw on rerun
                                st.session_state["skip_references"] = True
                            else:
                                st.session_state["skip_references"] = False
                                # --- Show references only for valid RAG answers ---
                                if (
                                    st.session_state.mode == "RAG"
                                    and st.session_state.last_context
                                ):
                                    coverage_answer_builder(
                                        query=st.session_state.last_user_message,
                                        retrieved_chunks=context_chunks,
                                        persona=st.session_state.persona,
                                    )

    container.markdown(reply, unsafe_allow_html=True)
    st.session_state.messages.append({"role": "assistant", "content": reply})
    if reply:
        save_message(st.session_state.session_id, "assistant", reply)

    st.session_state.disabled = False
    st.session_state.last_user_message = None
    st.rerun()


############################################################
# Sidebar Controls #
############################################################

with st.sidebar:
    st.subheader("Mode")

    locked = st.session_state.get("mode_locked", False)

    st.radio(
        "Select:",
        options=["Basic", "RAG", "Agentic"],
        index=(
            0
            if st.session_state.mode == "Basic"
            else 1 if st.session_state.mode == "RAG" else 2
        ),
        disabled=locked,
        on_change=mode_change_callback,  # Trigger the callback on change
        key="radio_mode",  # Value is stored in st.session_state.mode
    )

    if locked:
        st.caption(
            "Mode is locked for this conversation. To change it, start a new conversation."
        )

    st.subheader("🧹 Session Controls")
    st.markdown(f"**Session ID**: `{st.session_state.session_id[:8]}...`")

    if st.sidebar.button("🔄 Start new conversation"):
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.persona = None
        start_conversation(
            TelemetryContext(
                conversation_id=st.session_state.session_id,
                session_id=st.session_state.session_id,
                persona=st.session_state.persona,
                mode=st.session_state.mode,
            )
        )

        st.session_state.messages = [{"role": "assistant", "content": PERSONA_WELCOME}]
        save_message(st.session_state.session_id, "assistant", PERSONA_WELCOME)

        st.session_state.messages_loaded = True
        st.session_state.disabled = False
        st.session_state.last_user_message = None
        st.session_state.new_session_started = True

        st.session_state.mode_locked = False
        st.session_state.mode = "Basic"
        st.session_state.rag_ready = False
        st.session_state.rag_repo = None
        st.session_state.searcher = None
        st.session_state.ner_model = None
        st.session_state.retrieval_deps = None

        st.session_state.lg_graph = None
        st.session_state.lg_run_step = None
        st.session_state.lg_resume_step = None
        st.session_state.pending_interrupt = False
        st.session_state.pending_question = None
        st.session_state.use_resume = False

        st.session_state.pop("last_context", None)

        st.rerun()

    if st.session_state.persona is not None:
        st.subheader("Change persona")
        persona_value_map = {p.value: p for p in PERSONA_CONFIG}
        current_persona = persona_value_map.get(st.session_state.persona)
        for persona, config in PERSONA_CONFIG.items():
            disabled = current_persona == persona
            if st.button(config["label"], disabled=disabled):
                if not disabled:
                    set_persona(persona)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": config["changing"]}
                    )
                    st.rerun()

    render_log_container(build_telemetry_context().conversation_id)

