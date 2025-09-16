"""
This script sets up a simple chatbot interface using Streamlit.
It allows users to interact with a chatbot, displaying messages in a chat format.
The chatbot processes user input and generates responses using a custom function.
"""

############################################################
                # Imports #
############################################################

import streamlit as st
import uuid
from scripts.backend import save_message, load_history

# NEW: bring in the persona-change router and the logger factory
from utils.chat_utils import (
    process_question,
    init_chatbot,
    check_tone,
    detect_persona_change,  # NEW
)
from utils.logging_setup import get_loggers  # NEW-LOG
from config.config import LowTempModelConfig, LoggerConfig  # NEW-LOG

from utils.prompt_utils import (
    Persona,
    GREETING_MESSAGES,
    generate_system_prompt,
    Tone,
    Domain,
    PERSONA_WELCOME,
    PERSONA_CHANGING_MESSAGES,
)

from utils.policy_setup import policy_prompt_builder  # keep policy builder

############################################################
                # Page Configuration #
############################################################

st.set_page_config(page_title="Chatbot")
st.title("ProjectLens Chatbot")

# NEW-LOG: initialize loggers once per process (info + error)
logger_info, logger_error = get_loggers(LoggerConfig())  # NEW-LOG

############################################################
        # Session State for message history #
############################################################

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "system_prompt" not in st.session_state:
    main_prompt = generate_system_prompt(
        persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
        tone=Tone.GENERAL_TONE_PROMPT,
        domain=Domain.INSURANCE_DOMAIN_PROMPT,
    )
    policy_prompt = policy_prompt_builder(
        pdf_paths=[
            "./data/projectlens_master_expanded.pdf"
        ],
        max_pages=None,
        size_cap_mb=80,
        clean=True,
        band_lines=3,
    )
    st.session_state.system_prompt = (
            main_prompt + "\n\n" + policy_prompt
    )

if "messages_loaded" not in st.session_state:
    history = load_history(st.session_state.session_id)
    st.session_state.messages = history or []
    st.session_state.messages_loaded = True

if "models" not in st.session_state:
    init_chatbot(place="basic")
    init_chatbot(mcnf=LowTempModelConfig(), place="low_temp")

if "disabled" not in st.session_state:
    st.session_state.disabled = False

if "last_user_message" not in st.session_state:
    st.session_state.last_user_message = None

if "persona" not in st.session_state:
    st.session_state.persona = None

# Add a default assistant welcome message (only once at the beginning)
if len(st.session_state.messages) == 0:
    welcome = {"role": "assistant", "content": PERSONA_WELCOME}
    st.session_state.messages.append(welcome)
    save_message(st.session_state.session_id, "assistant", welcome["content"])

############################################################
            # Chat Loop & Display #
############################################################

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

############################################################
            # Persona Option 
############################################################

# Helper: persona config mapping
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

def set_persona(
    persona: Persona,
    *,                           # NEW-LOG: keyword-only extras to document switch provenance
    trigger: str = "manual",     # "manual" (buttons) | "auto" (router)
    source: str = "button",      # "top_buttons" | "sidebar" | "router" | etc.
    reason: str = "",            # classifier reason / human reason
    user_text: str = ""          # the user message that initiated the change
):
    """
    Set active persona, rebuild system prompt, and LOG the change if it actually changes.
    """
    old_persona = st.session_state.persona  # NEW-LOG
    st.session_state.persona = persona.value
    st.session_state.system_prompt = generate_system_prompt(
        persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
        tone=PERSONA_CONFIG[persona]["tone"],
        domain=Domain.INSURANCE_DOMAIN_PROMPT,
    )

    # NEW-LOG: only log if the target differs from the previous persona
    if (old_persona or "") != persona.value:
        try:
            logger_info.info(
                "persona_switch | session=%s | from=%s | to=%s | trigger=%s | source=%s | reason=%s | user_text=%s",
                st.session_state.session_id,
                old_persona,
                persona.value,
                trigger,
                source,
                (reason or "").replace("\n", " ")[:200],
                (user_text or "").replace("\n", " ")[:300],
            )
        except Exception:
            # keep UI resilient even if logging fails
            pass

if st.session_state.persona is None:
    cols = st.columns([1, 2, 2, 2, 1])
    for idx, persona in enumerate(PERSONA_CONFIG.keys(), start=1):
        with cols[idx]:
            if st.button(PERSONA_CONFIG[persona]["label"]):
                # NEW-LOG: include provenance for button-driven selection
                set_persona(persona, trigger="manual", source="top_buttons")  # NEW-LOG
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": PERSONA_CONFIG[persona]["greeting"],
                })
                st.rerun()
else:
    st.caption(f"Active persona: **{st.session_state.persona}**")

############################################################
    # Handling new user input & response processing #
############################################################

if st.session_state.get("new_session_started"):
    st.success("✅ New conversation started.")
    del st.session_state["new_session_started"]

# When the app is not currently processing, show an enabled chat input.
if st.session_state.persona is None:
    st.chat_input("Please select a persona above to start chatting.", disabled=True)
elif not st.session_state.disabled:
    prompt = st.chat_input("Type your message...", disabled=False)

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        save_message(st.session_state.session_id, "user", prompt)

        # Save the prompt for processing after rerun
        st.session_state.last_user_message = prompt
        st.session_state.disabled = True
        st.rerun()
else:
    st.chat_input("Processing your message, please wait...", disabled=True)

# Process the last user message if input is disabled
if st.session_state.disabled and st.session_state.last_user_message:
    # Map "policyholder"/"prospect"/"broker" -> Persona enum
    persona_value_map = {p.value: p for p in PERSONA_CONFIG}
    persona_obj = persona_value_map.get(st.session_state.persona)

    # NEW: LLM intent detection (history-isolated) for persona-switch directives
    detection = detect_persona_change(
        question=st.session_state.last_user_message,
        models=st.session_state.models,
        messages=[],  # important to avoid history leakage
        current_persona=persona_obj,
    )

    preface = ""
    if detection.get("should_switch"):
        target = detection.get("target_persona")
        if target:
            new_persona_enum = persona_value_map.get(target)
            if new_persona_enum and new_persona_enum != persona_obj:
                # NEW-LOG: include router provenance + reason + source user text
                set_persona(
                    new_persona_enum,
                    trigger="auto",
                    source="router",
                    reason=detection.get("reason", ""),
                    user_text=st.session_state.last_user_message,
                )
                preface = PERSONA_CONFIG[new_persona_enum]["changing"] + "\n\n"
                persona_obj = new_persona_enum  # ensure downstream uses updated tone
        elif detection.get("needs_clarification"):
            q = detection.get("clarifying_question") or \
                "Which persona should I switch to: Policyholder or Prospect?"
            with st.chat_message("assistant"):
                st.markdown(q)
            st.session_state.messages.append({"role": "assistant", "content": q})
            save_message(st.session_state.session_id, "assistant", q)
            st.session_state.disabled = False
            st.session_state.last_user_message = None
            st.rerun()

    # Remove persona-switch directive text before answering actual question
    clean_user_text = (detection.get("residual_user_text") or "").strip() or ""

    # Rebuild system prompt for the active persona
    if persona_obj:
        current_prompt = generate_system_prompt(
            persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
            tone=PERSONA_CONFIG[persona_obj]["tone"],
            domain=Domain.INSURANCE_DOMAIN_PROMPT,
        )
    else:
        current_prompt = st.session_state.system_prompt

    with st.chat_message("assistant"):
        container = st.empty()
        with st.spinner("Thinking..."):
            if clean_user_text:
                reply = process_question(
                    clean_user_text,
                    st.session_state.models,
                    current_prompt,
                    st.session_state.messages,
                )
            else:
                reply = ""  # switch-only message; no question to answer

        final_output = (preface + reply).strip()
        container.markdown(final_output)

        if reply.strip():
            verdict = check_tone(
                reply=reply,
                models=st.session_state.models,
                persona=persona_obj,
                messages=st.session_state.messages,
            )

    st.session_state.messages.append({"role": "assistant", "content": final_output})
    save_message(st.session_state.session_id, "assistant", final_output)

    st.session_state.messages.append({"role": "assistant", "content": reply})
    save_message(st.session_state.session_id, "assistant", reply)

    st.session_state.disabled = False # Re-enable input after processing
    st.session_state.last_user_message = None
    st.rerun()

#  Sidebar: Reset session
with st.sidebar:
    st.subheader("🧹 Session Controls")
    st.markdown(f"**Session ID**: `{st.session_state.session_id[:8]}...`")

    if st.sidebar.button("🔄 Start new conversation"):
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = [{"role": "assistant", "content": PERSONA_WELCOME}]
        save_message(st.session_state.session_id, "assistant", PERSONA_WELCOME)

        st.session_state.messages_loaded = True
        st.session_state.disabled = False
        st.session_state.last_user_message = None
        st.session_state.new_session_started = True
        st.session_state.persona = None
        st.rerun()

    if st.session_state.persona is not None:
        st.subheader("Change persona")
        persona_value_map = {p.value: p for p in PERSONA_CONFIG}
        current_persona = persona_value_map.get(st.session_state.persona)
        for persona, config in PERSONA_CONFIG.items():
            disabled = current_persona == persona
            if st.button(config["label"], disabled=disabled):
                if not disabled:
                    # NEW-LOG: include provenance for sidebar-driven switch
                    set_persona(persona, trigger="manual", source="sidebar")  # NEW-LOG
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": config["changing"],
                    })
                    st.rerun()
