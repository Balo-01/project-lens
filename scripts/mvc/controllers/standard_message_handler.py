import streamlit as st

from components.coverage_answer import coverage_answer_builder
from config.config import LoggerConfig, ModelConfig
from scripts.mvc.data.rag_resources import initialize_rag_resources
from scripts.vector_store.retriever import retrieve_context
from utils.chat_utils import (
    _attempt_input_redirect_langchain,
    _attempt_input_redirect_openai,
    answer_question,
    process_question,
)
from utils.guardrails_utils import guardrails_check_input, guardrails_check_output
from utils.logging_setup import get_loggers
from utils.persona_change_checker import check_persona_change
from utils.prompt_builder import build_prompt
from utils.prompt_utils import RAG_EXTRA_INSTRUCTIONS


def _get_module_loggers():
    return get_loggers(LoggerConfig())


def handle_standard_message(base_prompt: str) -> str:
    logger_info, _ = _get_module_loggers()

    if ModelConfig.OPTION == "VANILLA":
        input_redirect_function = _attempt_input_redirect_openai
    else:
        input_redirect_function = _attempt_input_redirect_langchain

    question = st.session_state.last_user_message
    blocked, sanitized_question = guardrails_check_input(
        question,
        logger_info,
        lambda: input_redirect_function(
            st.session_state.models.get("basic"),
            base_prompt,
            question,
            logger_info,
        ),
        ModelConfig,
    )

    if blocked:
        return sanitized_question or getattr(
            ModelConfig, "BLOCK_MSG", "Sorry, I can’t help with that."
        )

    persona_decision = check_persona_change(
        model=st.session_state.models.get("low_temp"),
        user_text=st.session_state.last_user_message,
        messages=st.session_state.messages,
        answer_function=answer_question,
    )
    if str(persona_decision).upper().startswith("YES:"):
        ...

    if st.session_state.mode == "RAG":
        initialize_rag_resources()

        if st.session_state.ner_model is not None:
            ner_result = st.session_state.ner_model.retrieve_and_mask_entities(
                st.session_state.last_user_message
            )
            st.session_state.entities = [
                entity["text"] for entity in ner_result["entities"]
            ]

        context_chunks = retrieve_context(
            st.session_state.last_user_message,
            st.session_state.retrieval_deps,
        )
        st.session_state.last_context = context_chunks

        rag_system_prompt = base_prompt + "\n\n" + RAG_EXTRA_INSTRUCTIONS
        only_text_chunks = [chunk["content"] for chunk in context_chunks]
        prompt_to_answer = build_prompt(
            only_text_chunks,
            st.session_state.last_user_message,
            rag_system_prompt,
        )
    else:
        context_chunks = []
        prompt_to_answer = base_prompt

    reply = process_question(
        st.session_state.last_user_message,
        st.session_state.models,
        prompt_to_answer,
        st.session_state.messages,
    )

    is_blocked, fallback_out = guardrails_check_output(question, reply, logger_info)
    if is_blocked:
        return fallback_out or getattr(
            ModelConfig, "BLOCK_MSG", "Sorry, I can’t help with that."
        )

    normalized_reply = " ".join(reply.lower().split())
    fallback_phrases = [
        "[fallback]",
        "i'm sorry",
        "i can only assist",
        "only answer",
        "not related to insurance",
        "cannot answer",
        "outside insurance",
        "not fully certain",
        "please escalate this to human review",
    ]

    if any(phrase in normalized_reply for phrase in fallback_phrases):
        st.session_state["skip_references"] = True
        return reply

    st.session_state["skip_references"] = False
    if st.session_state.mode == "RAG" and st.session_state.last_context:
        coverage_answer_builder(
            query=st.session_state.last_user_message,
            retrieved_chunks=context_chunks,
            persona=st.session_state.persona,
        )

    return reply
