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
from utils.chat_utils import process_question, init_chatbot, check_tone, answer_question
from utils.persona_change_checker import check_persona_change
from utils.prompt_utils import (
    Persona,
    GREETING_MESSAGES,
    generate_system_prompt,
    Tone,
    Domain,
    PERSONA_WELCOME,
    PERSONA_CHANGING_MESSAGES,
)
from config.config import LowTempModelConfig
from utils.policy_setup import policy_prompt_builder
from scripts.vector_store.retriever import retrieve_context
from utils.prompt_builder import build_prompt
from scripts.vector_store.search import EntityProcessor, DocumentSearcher
from scripts.vector_store.document_repository import DocumentsRepository


############################################################
# Page Configuration #
############################################################

# Set the page title in browser tab
st.set_page_config(page_title="Chatbot")

# Display the main title on the page
st.title("ProjectLens Chatbot")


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
        pdf_paths=["./data/projectlens_master_expanded.pdf"],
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
    init_chatbot(place='basic')
    init_chatbot(mcnf=LowTempModelConfig(), place='low_temp')

if "ner_model" not in st.session_state:
    st.session_state.ner_model = None 

if "disabled" not in st.session_state:
    st.session_state.disabled = False

if "last_user_message" not in st.session_state:
    st.session_state.last_user_message = None

if "persona" not in st.session_state:
    st.session_state.persona = None

if "entities" not in st.session_state:
    st.session_state.entities = []

if "mode" not in st.session_state:
    st.session_state.mode = "Basic"

if "rag_ready" not in st.session_state:
    st.session_state.rag_ready = False

if "mode_locked" not in st.session_state:
    st.session_state.mode_locked = False

# Add a default assistant welcome message (only once at the beginning)
if len(st.session_state.messages) == 0:
    welcome = {"role": "assistant", "content": PERSONA_WELCOME}
    st.session_state.messages.append(welcome)
    save_message(st.session_state.session_id, "assistant", welcome["content"])

############################################################
# Chat Loop & Display #
############################################################

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):  # Chat bubbles depending on role
        st.markdown(msg["content"])  # Display the content of the message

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


def set_persona(persona):
    st.session_state.persona = persona.value
    st.session_state.system_prompt = generate_system_prompt(
        persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
        tone=PERSONA_CONFIG[persona]["tone"],
        domain=Domain.INSURANCE_DOMAIN_PROMPT,
    )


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
        entities_display = ", ".join(st.session_state.entities)
        st.caption(f"Used entities for exact match: **{entities_display}**")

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
    prompt = st.chat_input(
        "Type your message...", disabled=False
    )  # Prompt for user input

    if prompt:
        # Save user's message to the session state
        st.session_state.messages.append({"role": "user", "content": prompt})
        save_message(st.session_state.session_id, "user", prompt)

        # Save the prompt for processing after rerun
        st.session_state.last_user_message = prompt
        st.session_state.disabled = True
        if not st.session_state.mode_locked:
            st.session_state.mode_locked = True
        st.rerun()  # Rerun the app to update the chat display
else:
    st.chat_input("Processing your message, please wait...", disabled=True)

    # Assistant reply area
    # Process the last user message if input is disabled
if st.session_state.disabled and st.session_state.last_user_message:
    # Determine the system prompt based on the selected persona (refactored)
    persona_value_map = {p.value: p for p in PERSONA_CONFIG}
    persona_obj = persona_value_map.get(st.session_state.persona)
    if persona_obj:
        current_prompt = generate_system_prompt(
            persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
            tone=PERSONA_CONFIG[persona_obj]["tone"],
            domain=Domain.INSURANCE_DOMAIN_PROMPT,
        )
    else:
        current_prompt = st.session_state.system_prompt

    with st.chat_message("assistant"):
        container = st.empty()  # Reserve a container to stream the reply
        with st.spinner("Thinking..."):
            # --- Persona change detection (runs before guardrails & routing) ---
            persona_decision = check_persona_change(
                model=st.session_state.models.get("low_temp"),
                user_text=st.session_state.last_user_message,
                messages=st.session_state.messages,
                answer_function=answer_question,
            )

            # If user asked to change persona, switch and short-circuit this turn
            if str(persona_decision).upper().startswith("YES:"):
                target = str(persona_decision).split(":", 1)[1].strip()
                persona_value_map = {p.value: p for p in PERSONA_CONFIG}
                # map label back to enum by name
                target_enum = None
                for enum_key in persona_value_map.values():
                    if enum_key.name.upper() == target:
                        target_enum = enum_key
                        break
                if target_enum is not None:
                    set_persona(target_enum)
                    # Announce the change using configured message
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": PERSONA_CONFIG[target_enum]["changing"],
                        }
                    )
                    save_message(
                        st.session_state.session_id,
                        "assistant",
                        PERSONA_CONFIG[target_enum]["changing"],
                    )
                    st.session_state.disabled = False
                    st.session_state.last_user_message = None
                    st.rerun()

            if st.session_state.mode == "RAG":
                context_chunks = retrieve_context(st.session_state.last_user_message)
                prompt_to_answer = build_prompt(context_chunks, st.session_state.last_user_message, current_prompt)
            else:
                prompt_to_answer = current_prompt

            reply = process_question(
                st.session_state.last_user_message,
                st.session_state.models,
                prompt_to_answer,
                st.session_state.messages,
            )
            # test with commented rows
#            reply = st.session_state.ner_model.retrieve_and_mask_entities(
#                text=st.session_state.last_user_message,
#                save_entities=True
#            ).get("masked_text", "")
        container.markdown(reply) # Display the assistant’s response

        verdict = check_tone(
            reply=reply,
            models=st.session_state.models,
            persona=persona_obj,
            messages=st.session_state.messages,
        )

    st.session_state.messages.append({"role": "assistant", "content": reply})
    save_message(st.session_state.session_id, "assistant", reply)

    st.session_state.disabled = False  # Re-enable input after processing
    st.session_state.last_user_message = None
    st.rerun()

#  Sidebar: Reset session
with st.sidebar:
    st.subheader("Mode")

    locked = st.session_state.get("mode_locked", False)
    current_mode = st.session_state.mode

    chosen = st.radio(
        "Select:",
        options=["Basic", "RAG"],
        index=0 if current_mode == "Basic" else 1,
        disabled=locked,
    )    
    
    if locked:
        st.caption("Mode is locked for this conversation. To change it, start a new conversation.")
    else:
        if chosen != current_mode:
            st.session_state.mode = chosen

    if st.session_state.mode == "RAG" and not st.session_state.rag_ready:
        try:
            st.session_state.rag_repo = DocumentsRepository()
            st.session_state.searcher = DocumentSearcher(st.session_state.rag_repo)
        except Exception:
            st.session_state.rag_repo = None
            st.session_state.searcher = None

        if st.session_state.ner_model is None:
            try:
                st.session_state.ner_model = EntityProcessor()
            except Exception:
                st.session_state.ner_model = None

        st.session_state.rag_ready = True
        st.rerun()


    st.subheader("🧹 Session Controls")
    st.markdown(f"**Session ID**: `{st.session_state.session_id[:8]}...`")

    if st.sidebar.button("🔄 Start new conversation"):
        # Creates new session id and resets messages
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = [{"role": "assistant", "content": PERSONA_WELCOME}]
        save_message(st.session_state.session_id, "assistant", PERSONA_WELCOME)

        st.session_state.messages_loaded = True
        st.session_state.disabled = False
        st.session_state.last_user_message = None
        st.session_state.new_session_started = True
        st.session_state.persona = None

        st.session_state.mode_locked = False
        st.session_state.mode = "Basic"
        st.session_state.rag_ready = False
        st.session_state.rag_repo = None
        st.session_state.searcher = None
        st.session_state.ner_model = None

        st.rerun()

    # Change persona buttons (visible only after a persona is selected, refactored)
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
