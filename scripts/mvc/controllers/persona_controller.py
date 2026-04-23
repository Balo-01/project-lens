import streamlit as st

from utils.prompt_utils import (
    Domain,
    GREETING_MESSAGES,
    PERSONA_CHANGING_MESSAGES,
    Persona,
    Tone,
    generate_system_prompt,
)


def get_persona_config() -> dict:
    return {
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


def set_persona(persona, persona_config: dict) -> None:
    st.session_state.persona = persona.value
    st.session_state.system_prompt = generate_system_prompt(
        persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
        tone=persona_config[persona]["tone"],
        domain=Domain.INSURANCE_DOMAIN_PROMPT,
    )


def render_persona_header(persona_config: dict) -> None:
    if st.session_state.persona is None:
        cols = st.columns([1, 2, 2, 2, 1])
        for idx, persona in enumerate(persona_config.keys(), start=1):
            with cols[idx]:
                if st.button(persona_config[persona]["label"]):
                    set_persona(persona, persona_config)
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": persona_config[persona]["greeting"],
                        }
                    )
                    st.rerun()
        return

    st.caption(f"Active persona: **{st.session_state.persona}**")
    st.caption(f"Mode: **{st.session_state.mode}**")
    if st.session_state.entities:
        st.caption(
            f"Used entities for exact match: {', '.join(st.session_state.entities)}"
        )


def render_persona_change_controls(persona_config: dict) -> None:
    if st.session_state.persona is None:
        return

    st.subheader("Change persona")
    persona_value_map = {p.value: p for p in persona_config}
    current_persona = persona_value_map.get(st.session_state.persona)

    for persona, config in persona_config.items():
        disabled = current_persona == persona
        if st.button(config["label"], disabled=disabled) and not disabled:
            set_persona(persona, persona_config)
            st.session_state.messages.append(
                {"role": "assistant", "content": config["changing"]}
            )
            st.rerun()