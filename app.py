"""
ProjectLens Chatbot – RAG + Basic mode with clean reference handling
"""

############################################################
# Imports #
############################################################

import streamlit as st
import uuid
from scripts.backend import save_message, load_history
from utils.chat_utils import process_question, init_chatbot, check_tone, answer_question
from components.coverage_answer import coverage_answer_builder
from utils.persona_change_checker import check_persona_change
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
from config.config import LowTempModelConfig, ModelConfig, LoggerConfig
from utils.policy_setup import policy_prompt_builder
from scripts.vector_store.retriever import retrieve_context, load_policies_for_prompt
from utils.prompt_builder import build_prompt
from scripts.vector_store.search import EntityProcessor, DocumentSearcher
from scripts.vector_store.document_repository import DocumentsRepository
from scripts.langgraph.main_agent import run_chat_turn  # <-- import the graph runner
from utils.guardrails_utils import guardrails_check_input, guardrails_check_output
from utils.logging_setup import get_loggers
from utils.chat_utils import (
    _attempt_input_redirect_openai,
    _attempt_input_redirect_langchain,
)

logger_info, logger_error = get_loggers(LoggerConfig())


############################################################
# Page Configuration #
############################################################

st.set_page_config(page_title="Chatbot")
st.title("ProjectLens Chatbot")

############################################################
# Session State Initialization #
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
    init_chatbot(place="basic")
    init_chatbot(mcnf=LowTempModelConfig(), place="low_temp")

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
        st.markdown(msg["content"])

# If last message was RAG response → re-display references
# --- Re-display references only if last reply was valid RAG answer ---
if (
    st.session_state.mode == "RAG"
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


def set_persona(persona):
    st.session_state.persona = persona.value
    st.session_state.system_prompt = generate_system_prompt(
        persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
        tone=PERSONA_CONFIG[persona]["tone"],
        domain=Domain.INSURANCE_DOMAIN_PROMPT,
    )


def mode_change_callback():
    # change the mode in the session state to the selected radio button value
    st.session_state.mode = st.session_state.radio_mode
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
        st.session_state.messages.append({"role": "user", "content": prompt})
        save_message(st.session_state.session_id, "user", prompt)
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
    # --- Build base system prompt depending on persona ---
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

        with st.spinner("Thinking..."):

            updated_messages, reply = run_chat_turn(
                messages_dict=st.session_state.messages,
                models=st.session_state.get("models"),
                system_prompt=st.session_state.get("system_prompt"),
            )

            st.session_state.messages = updated_messages

            container.markdown(reply, unsafe_allow_html=True)

            # if ModelConfig.OPTION == "VANILLA":
            #     input_redirect_function = _attempt_input_redirect_openai
            # else:
            #     input_redirect_function = _attempt_input_redirect_langchain

            # question = st.session_state.last_user_message

            # blocked, sanitized_question = guardrails_check_input(
            #     question,
            #     logger_info,
            #     lambda: input_redirect_function(
            #         st.session_state.models.get("basic"),
            #         base_prompt,
            #         question,
            #         logger_info,
            #     ),
            #     ModelConfig,
            # )

            # if blocked:
            #     reply = sanitized_question

            # else:
            #     # --- Check if user requested persona change ---
            #     persona_decision = check_persona_change(
            #         model=st.session_state.models.get("low_temp"),
            #         user_text=st.session_state.last_user_message,
            #         messages=st.session_state.messages,
            #         answer_function=answer_question,
            #     )
            #     if str(persona_decision).upper().startswith("YES:"):
            #         # handled by existing persona switch logic
            #         ...

            #     # --- Retrieve RAG context ---
            #     context_chunks = retrieve_context(st.session_state.last_user_message)
            #     st.session_state.last_context = context_chunks
            #     extra_policy_context = load_policies_for_prompt()

            #     # --- Build prompt depending on mode ---
            #     if st.session_state.mode == "RAG":
            #         rag_system_prompt = base_prompt + "\n\n" + RAG_EXTRA_INSTRUCTIONS
            #         only_text_chunks = [c["content"] for c in context_chunks]
            #         if extra_policy_context:
            #             only_text_chunks.append(
            #                 extra_policy_context
            #             )  # injectam toate politele

            #         prompt_to_answer = build_prompt(
            #             only_text_chunks,
            #             st.session_state.last_user_message,
            #             rag_system_prompt,
            #         )

            #     else:
            #         prompt_to_answer = base_prompt + extra_policy_context

            #     # --- Query LLM and generate reply ---
            #     reply = process_question(
            #         st.session_state.last_user_message,
            #         st.session_state.models,
            #         prompt_to_answer,
            #         st.session_state.messages,
            #     )

            #     is_blocked, fallback_out = guardrails_check_output(
            #         sanitized_question, reply, logger_info
            #     )

            #     if is_blocked:
            #         reply = fallback_out or getattr(
            #             ModelConfig, "BLOCK_MSG", "Sorry, I can’t help with that."
            #         )

        # # --- Normalize reply for keyword detection ---
        # normalized_reply = " ".join(reply.lower().split())

        # # --- Detect fallback / uncertainty messages ---
        # fallback_phrases = [
        #     "[fallback]",
        #     "i'm sorry",
        #     "i can only assist",
        #     "only answer",
        #     "not related to insurance",
        #     "cannot answer",
        #     "outside insurance",
        #     "not fully certain",
        #     "please escalate this to human review",
        # ]

        # # --- Handle fallback or uncertain responses ---
        # if any(x in normalized_reply for x in fallback_phrases):
        #     # Store flag to skip reference redraw on rerun
        #     st.session_state["skip_references"] = True
        #     container.markdown(reply, unsafe_allow_html=True)
        # else:
        #     st.session_state["skip_references"] = False
        #     # --- Show references only for valid RAG answers ---
        #     if st.session_state.mode == "RAG" and st.session_state.last_context:
        #         coverage_answer_builder(
        #             query=st.session_state.last_user_message,
        #             retrieved_chunks=context_chunks,
        #             persona=st.session_state.persona,
        #         )
        #     container.markdown(reply, unsafe_allow_html=True)

    save_message(st.session_state.session_id, "assistant", reply)
    st.session_state.disabled = False
    st.session_state.last_user_message = None
    st.rerun()

    #     with st.spinner("Thinking..."):
    #         # --- Check if user requested persona change ---
    #         persona_decision = check_persona_change(
    #             model=st.session_state.models.get("low_temp"),
    #             user_text=st.session_state.last_user_message,
    #             messages=st.session_state.messages,
    #             answer_function=answer_question,
    #         )
    #         if str(persona_decision).upper().startswith("YES:"):
    #             # handled by existing persona switch logic
    #             ...

    #         # --- Retrieve RAG context ---
    #         context_chunks = retrieve_context(st.session_state.last_user_message)
    #         st.session_state.last_context = context_chunks

    #         # --- Build prompt depending on mode ---
    #         if st.session_state.mode == "RAG":
    #             rag_system_prompt = base_prompt + "\n\n" + RAG_EXTRA_INSTRUCTIONS
    #             only_text_chunks = [c["content"] for c in context_chunks]
    #             prompt_to_answer = build_prompt(
    #                 only_text_chunks,
    #                 st.session_state.last_user_message,
    #                 rag_system_prompt
    #             )
    #         else:
    #             prompt_to_answer = base_prompt

    #         # --- Query LLM and generate reply ---
    #         reply = process_question(
    #             st.session_state.last_user_message,
    #             st.session_state.models,
    #             prompt_to_answer,
    #             st.session_state.messages,
    #         )

    #     # --- Normalize reply for keyword detection ---
    #     normalized_reply = " ".join(reply.lower().split())

    #     # --- Detect fallback / uncertainty messages ---
    #     fallback_phrases = [
    #         "[fallback]",
    #         "i'm sorry",
    #         "i can only assist",
    #         "only answer",
    #         "not related to insurance",
    #         "cannot answer",
    #         "outside insurance",
    #         "not fully certain",
    #         "please escalate this to human review"
    #     ]

    #     # --- Handle fallback or uncertain responses ---
    #     if any(x in normalized_reply for x in fallback_phrases):
    #         # Store flag to skip reference redraw on rerun
    #         st.session_state["skip_references"] = True
    #         container.markdown(reply, unsafe_allow_html=True)
    #     else:
    #         st.session_state["skip_references"] = False
    #         # --- Show references only for valid RAG answers ---
    #         if st.session_state.mode == "RAG" and st.session_state.last_context:
    #             coverage_answer_builder(
    #                 query=st.session_state.last_user_message,
    #                 retrieved_chunks=context_chunks,
    #                 persona=st.session_state.persona
    #             )
    #         container.markdown(reply, unsafe_allow_html=True)

    # # --- Save message history and reset UI state ---
    # st.session_state.messages.append({"role": "assistant", "content": reply})
    # save_message(st.session_state.session_id, "assistant", reply)
    # st.session_state.disabled = False
    # st.session_state.last_user_message = None
    # st.rerun()


############################################################
# Sidebar Controls #
############################################################

with st.sidebar:
    st.subheader("Mode")

    locked = st.session_state.get("mode_locked", False)

    st.radio(
        "Select:",
        options=["Basic", "RAG"],
        index=0 if st.session_state.mode == "Basic" else 1,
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
