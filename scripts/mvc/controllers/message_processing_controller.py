import streamlit as st

from scripts.backend import save_message
from scripts.mvc.controllers.agentic_message_handler import handle_agentic_message
from scripts.mvc.controllers.standard_message_handler import handle_standard_message
from utils.openai_monitor import TelemetryContext, bind_telemetry_context
from utils.prompt_utils import (
    Domain,
    Persona,
    generate_system_prompt,
)


def process_pending_message(persona_config: dict, logger_info) -> None:
    if not (st.session_state.disabled and st.session_state.last_user_message):
        return

    telemetry_ctx = TelemetryContext(
        conversation_id=st.session_state.session_id,
        session_id=st.session_state.session_id,
        persona=st.session_state.persona,
        mode=st.session_state.mode,
    )

    persona_value_map = {p.value: p for p in persona_config}
    persona_obj = persona_value_map.get(st.session_state.persona)

    if persona_obj:
        base_prompt = generate_system_prompt(
            persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
            tone=persona_config[persona_obj]["tone"],
            domain=Domain.INSURANCE_DOMAIN_PROMPT,
        )
    else:
        base_prompt = st.session_state.system_prompt

    with st.chat_message("assistant"):
        container = st.empty()

        st.session_state.entities = []
        st.session_state.pop("last_context", None)

        with bind_telemetry_context(telemetry_ctx):
            with st.spinner("Thinking..."):
                if st.session_state.mode == "Agentic":
                    reply = handle_agentic_message(container, base_prompt)
                else:
                    reply = handle_standard_message(base_prompt, logger_info)

    container.markdown(reply, unsafe_allow_html=True)
    st.session_state.messages.append({"role": "assistant", "content": reply})
    if reply:
        save_message(st.session_state.session_id, "assistant", reply)

    st.session_state.disabled = False
    st.session_state.last_user_message = None
    st.rerun()
