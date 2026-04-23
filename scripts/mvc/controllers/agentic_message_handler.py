import base64
from pathlib import Path

import streamlit as st

from components.coverage_answer import coverage_answer_builder
from scripts.backend import save_message
from scripts.mvc.controllers.agent_graph_controller import ensure_agent_graph
from scripts.mvc.data.rag_resources import initialize_rag_resources


def handle_agentic_message(container, base_prompt: str) -> str:
    initialize_rag_resources()
    ensure_agent_graph()

    if not callable(st.session_state.lg_run_step):
        raise RuntimeError(
            "Agentic runner is not initialized. Please switch mode to Basic and back to Agentic."
        )

    if st.session_state.use_resume and st.session_state.pending_interrupt:
        result = st.session_state.lg_resume_step(
            thread_id=st.session_state.session_id,
            human_value=st.session_state.last_user_message,
        )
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

    interrupts = result.get("__interrupt__") or []
    if interrupts:
        intr = interrupts[0]
        clarification = intr.value.get("question", "Could you clarify your question?")
        container.markdown(clarification, unsafe_allow_html=True)

        st.session_state.messages.append({"role": "assistant", "content": clarification})
        save_message(st.session_state.session_id, "assistant", clarification)

        st.session_state.pending_interrupt = True
        st.session_state.pending_question = clarification
        st.session_state["skip_references"] = True
        st.session_state.disabled = False
        st.session_state.last_user_message = None
        st.rerun()

    reply = result.get("answer", "")
    pdf_path = result.get("policy_pdf_path")

    if pdf_path:
        filename = Path(pdf_path).name
        with open(pdf_path, "rb") as pdf_file:
            b64 = base64.b64encode(pdf_file.read()).decode("utf-8")
        reply += (
            f'\n\n<a href="data:application/pdf;base64,{b64}" '
            f'download="{filename}">Click to download your generated travel policy PDF: ({filename})</a>'
        )

    if result.get("context_chunks"):
        st.session_state.last_context = result["context_chunks"]

    st.session_state["skip_references"] = not result.get("show_references", False)

    if result.get("show_references") and result.get("context_chunks"):
        coverage_answer_builder(
            query=st.session_state.last_user_message or "",
            retrieved_chunks=result["context_chunks"],
            persona=st.session_state.persona,
        )

    return reply