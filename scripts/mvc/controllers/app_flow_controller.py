import streamlit as st

from components.coverage_answer import coverage_answer_builder
from components.log_container import render_log_container
from scripts.backend import save_message
from scripts.mvc.controllers.agent_graph_controller import ensure_agent_graph
from scripts.mvc.controllers.message_processing_controller import process_pending_message
from scripts.mvc.controllers.mode_controller import mode_change_callback
from scripts.mvc.controllers.persona_controller import (
    get_persona_config,
    render_persona_change_controls,
    render_persona_header,
)
from scripts.mvc.controllers.session_state_controller import (
    initialize_session_state,
    reset_conversation_state,
)
from scripts.mvc.data.rag_resources import initialize_rag_resources
from utils.openai_monitor import on_new_message
from utils.prompt_utils import PERSONA_WELCOME


def _ensure_welcome_message() -> None:
    if len(st.session_state.messages) == 0:
        welcome = {"role": "assistant", "content": PERSONA_WELCOME}
        st.session_state.messages.append(welcome)
        save_message(st.session_state.session_id, "assistant", welcome["content"])


def _render_chat_history_and_references() -> None:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"], unsafe_allow_html=True)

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


def _handle_input() -> None:
    if st.session_state.get("new_session_started"):
        st.success("✅ New conversation started.")
        del st.session_state["new_session_started"]

    if st.session_state.get("startup_warning"):
        st.warning(st.session_state.startup_warning)

    if st.session_state.persona is None:
        st.chat_input("Please select a persona above to start chatting.", disabled=True)
        return

    if not st.session_state.get("chat_available", True):
        st.chat_input("Chat is disabled until OPENAI_API_KEY is configured.", disabled=True)
        return

    if st.session_state.disabled:
        st.chat_input("Processing your message, please wait...", disabled=True)
        return

    prompt = st.chat_input("Type your message...", disabled=False)
    if not prompt:
        return

    on_new_message(
        prompt,
        st.session_state.persona,
        st.session_state.mode,
        conversation_id=st.session_state.session_id,
    )

    st.session_state.messages.append({"role": "user", "content": prompt})
    save_message(st.session_state.session_id, "user", prompt)

    st.session_state.use_resume = bool(st.session_state.pending_interrupt)
    st.session_state.last_user_message = prompt
    st.session_state.disabled = True
    if not st.session_state.mode_locked:
        st.session_state.mode_locked = True
    st.rerun()


def _render_sidebar(persona_config: dict) -> None:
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
            on_change=mode_change_callback,
            key="radio_mode",
        )

        if locked:
            st.caption(
                "Mode is locked for this conversation. To change it, start a new conversation."
            )

        st.subheader("🧹 Session Controls")
        st.markdown(f"**Session ID**: `{st.session_state.session_id[:8]}...`")

        if st.sidebar.button("🔄 Start new conversation"):
            reset_conversation_state()
            st.rerun()

        render_persona_change_controls(persona_config)
        render_log_container(st.session_state.session_id)


def run_app_flow(logger_info) -> None:
    initialize_session_state()
    _ensure_welcome_message()

    persona_config = get_persona_config()

    if st.session_state.get("chat_available", True) and st.session_state.mode in ("RAG", "Agentic"):
        initialize_rag_resources()

    if st.session_state.mode == "Agentic":
        ensure_agent_graph()

    _render_chat_history_and_references()
    render_persona_header(persona_config)
    _handle_input()
    process_pending_message(persona_config=persona_config, logger_info=logger_info)
    _render_sidebar(persona_config)
