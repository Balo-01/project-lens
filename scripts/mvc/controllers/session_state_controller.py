import uuid

import streamlit as st

from scripts.backend import load_history, save_message
from scripts.mvc.controllers.startup_controller import (
    ensure_models,
    ensure_system_prompt,
    initialize_app_services,
)
from utils.openai_monitor import (
    TelemetryContext,
    instrument_openai_client,
    start_conversation,
)
from utils.prompt_utils import PERSONA_WELCOME


def initialize_session_state() -> None:
    if st.session_state.pop("_sync_radio_mode", False):
        st.session_state.radio_mode = st.session_state.get("mode", "Basic")

    if "chat_available" not in st.session_state:
        st.session_state.chat_available = True

    if "startup_warning" not in st.session_state:
        st.session_state.startup_warning = None

    if "mode" not in st.session_state:
        st.session_state.mode = "Basic"

    if "radio_mode" not in st.session_state:
        st.session_state.radio_mode = st.session_state.mode

    if "mode_locked" not in st.session_state:
        st.session_state.mode_locked = False

    if "openai_instrumented" not in st.session_state:
        instrument_openai_client()
        st.session_state.openai_instrumented = True

    initialize_app_services()

    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
        start_conversation(
            TelemetryContext(
                conversation_id=st.session_state.session_id,
                session_id=st.session_state.session_id,
                persona=st.session_state.get("persona"),
                mode=st.session_state.mode,
            )
        )

    ensure_system_prompt()

    if "messages_loaded" not in st.session_state:
        history = load_history(st.session_state.session_id)
        st.session_state.messages = history or []
        st.session_state.messages_loaded = True

    ensure_models()

    if "ner_model" not in st.session_state:
        st.session_state.ner_model = None

    if "disabled" not in st.session_state:
        st.session_state.disabled = False

    if "retrieval_deps" not in st.session_state:
        st.session_state.retrieval_deps = None

    if "last_user_message" not in st.session_state:
        st.session_state.last_user_message = None

    if "persona" not in st.session_state:
        st.session_state.persona = None

    if "entities" not in st.session_state:
        st.session_state.entities = []

    if "rag_ready" not in st.session_state:
        st.session_state.rag_ready = False

    if "pending_interrupt" not in st.session_state:
        st.session_state.pending_interrupt = False
    if "pending_question" not in st.session_state:
        st.session_state.pending_question = None
    if "use_resume" not in st.session_state:
        st.session_state.use_resume = False

    if "lg_graph" not in st.session_state:
        st.session_state.lg_graph = None
    if "lg_run_step" not in st.session_state:
        st.session_state.lg_run_step = None
    if "lg_resume_step" not in st.session_state:
        st.session_state.lg_resume_step = None


def reset_conversation_state() -> None:
    st.session_state.session_id = str(uuid.uuid4())
    start_conversation(
        TelemetryContext(
            conversation_id=st.session_state.session_id,
            session_id=st.session_state.session_id,
            persona=None,
            mode=st.session_state.mode,
        )
    )
    st.session_state.messages = [{"role": "assistant", "content": PERSONA_WELCOME}]
    save_message(st.session_state.session_id, "assistant", PERSONA_WELCOME)

    st.session_state.messages_loaded = True
    st.session_state.disabled = False
    st.session_state.last_user_message = None
    st.session_state.new_session_started = True
    st.session_state.persona = None

    st.session_state.mode_locked = False
    st.session_state.mode = "Basic"
    st.session_state._sync_radio_mode = True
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
