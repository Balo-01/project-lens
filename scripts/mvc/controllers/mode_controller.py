import streamlit as st

from scripts.mvc.controllers.agent_graph_controller import ensure_agent_graph
from scripts.mvc.data.rag_resources import initialize_rag_resources


def mode_change_callback() -> None:
    selected_mode = st.session_state.get(
        "radio_mode", st.session_state.get("mode", "Basic")
    )
    st.session_state.mode = selected_mode

    if st.session_state.mode in ("RAG", "Agentic") and not st.session_state.rag_ready:
        initialize_rag_resources()

    if st.session_state.mode == "Agentic":
        ensure_agent_graph()