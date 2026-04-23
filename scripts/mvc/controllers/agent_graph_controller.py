import streamlit as st

from scripts.langgraph.main_agent import get_agent_graph


def ensure_agent_graph() -> None:
    if (
        not st.session_state.get("chat_available", True)
        or not st.session_state.models
        or st.session_state.get("retrieval_deps") is None
    ):
        return

    if (
        st.session_state.lg_graph is None
        or st.session_state.lg_run_step is None
        or st.session_state.lg_resume_step is None
    ):
        graph, run_step, resume_step = get_agent_graph(
            models=st.session_state.models,
            retrieval_deps=st.session_state.retrieval_deps,
            persona=st.session_state.persona,
            base_system_prompt=st.session_state.system_prompt,
        )
        st.session_state.lg_graph = graph
        st.session_state.lg_run_step = run_step
        st.session_state.lg_resume_step = resume_step