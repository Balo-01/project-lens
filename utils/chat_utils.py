from __future__ import annotations

import os
import streamlit as st
from logging import Logger
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError
from typing import Union

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import BaseMessage
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel

from utils.prompt_router import check_question_domain
from utils.tone_checker import check_answer_tone
from utils.prompt_utils import Persona


from utils.logging_setup import get_loggers
from config.config import ModelConfig, LoggerConfig

from utils.guardrails_utils import guardrails_check_output, guardrails_check_input

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


def answer_question(
    question: str,
    model: Union[BaseChatModel, OpenAI],
    system_prompt: str = "",
    messages: list[BaseMessage] = [],
    guardrails_check_input: bool = True,
    guardrails_check_output: bool = True,
) -> str:
    """
    Processes a user question using the selected model and system prompt, returning the chatbot's reply.

    Args:
        question (str): The user's input question.
        model: The model instance to use for generating a response.
        system_prompt (str): The system prompt to guide the model's behavior.
        messages (list): The chat history messages.
        guardrails_check_input (bool, optional): Whether to apply input guardrails.
        guardrails_check_output (bool, optional): Whether to apply output guardrails.

    Returns:
        str: The chatbot's reply to the question.
    """
    logger_info, logger_error = get_loggers(LoggerConfig())

    try:

        if ModelConfig.OPTION == "VANILLA":
            result = run_chat(
                ModelConfig,
                model,
                logger_info,
                logger_error,
                question,
                system_prompt,
                messages,
                guardrails_check_input,
                guardrails_check_output,
            )
            return result["content"]

        result = run_chat_langchain(
            ModelConfig,
            model,
            logger_info,
            logger_error,
            question,
            system_prompt,
            messages,
            guardrails_check_input,
            guardrails_check_output,
        )
        return result["content"]

    except Exception as e:
        logger_error.error("Error processing question: %s", str(e), exc_info=True)
        return "An error occurred while processing your question."


def process_question(
    question: str,
    models: dict,
    system_prompt: str = "",
    messages: list[BaseMessage] = [],
) -> str:
    # 1. Check if the question is related to insurance domain
    domain_check_response = check_question_domain(
        models.get("low_temp"), question, messages, answer_function=answer_question
    )
    # 2. If not NO, answer the question using the model and system prompt
    if domain_check_response.lower() == "no":
        return "I'm sorry, I can only answer questions related to insurance."
    return answer_question(question, models.get("basic"), system_prompt, messages)


def init_chatbot(
    mcnf: ModelConfig = ModelConfig, place: str = "basic"
) -> Union[BaseChatModel, OpenAI]:
    """
    Initializes and stores a chatbot model in the Streamlit session state.

    Args:
        mcnf (ModelConfig, optional): The model configuration to use.
        place (str, optional): The key under which to store the model.
            If '' - it will not save in st.session_state.

    Returns:
        None
    """
    print("Initializing chatbot with option:", mcnf.OPTION)

    if mcnf.OPTION == "VANILLA":
        model = OpenAI(api_key=OPENAI_API_KEY)
        model.temperature = mcnf.TEMPERATURE
        model.max_tokens = mcnf.MAX_TOKENS
        model.top_p = mcnf.TOP_P
        model.model_name = mcnf.MODEL

    else:
        model = init_chat_model(
            model=mcnf.MODEL,
            model_provider=mcnf.MODEL_PROVIDER,
            api_key=OPENAI_API_KEY,
            temperature=mcnf.TEMPERATURE,
            max_tokens=mcnf.MAX_TOKENS,
            top_p=mcnf.TOP_P,
        )

    if place != "":
        # if we do not want to store the model, but just to use
        if "models" not in st.session_state:
            st.session_state.models = {place: model}
        else:
            st.session_state.models[place] = model

    return model


def run_chat_langchain(
    config: ModelConfig,
    model: BaseChatModel,
    logger_info: Logger,
    logger_error: Logger,
    question: str,
    system_prompt: str = "",
    chat_history: list[BaseMessage] = [],
    guardrails_check_input: bool = True,
    guardrails_check_output: bool = True,
) -> dict:
    """
    Runs a chat interaction using LangChain and NeMo guardrails for input and output safety, returns the model's output.

    Args:
        config: The model configuration object.
        question (str): The user's input question.
        logger_info: The logger instance for logging info events.
        logger_error: The logger instance for logging error events.
        model: The LangChain model instance.
        system_prompt (str, optional): The system prompt for the model.
        chat_history (list[BaseMessage], optional): The chat history messages.
        guardrails_check_input (bool, optional): Whether to apply input guardrails.
        guardrails_check_output (bool, optional): Whether to apply output guardrails.

    Returns:
        dict: A dictionary with keys 'content' (str) and 'error' (str or None).
    """
    try:
        logger_info.info("Starting chat call using LangChain.")

        sanitized_question = question

        # if guardrails_check_input:

        #     blocked, sanitized_question = guardrails_check_input(
        #         question,
        #         logger_info,
        #         lambda: _attempt_input_redirect_langchain(
        #             model, system_prompt, question, logger_info
        #         ),
        #         config,
        #     )
        #     if blocked:
        #         return {"content": sanitized_question}

        # else:
        #     sanitized_question = question

        prompt_template = ChatPromptTemplate.from_messages(
            [
                ("system", system_prompt),
                MessagesPlaceholder("chat_history"),
                ("user", "{user_input}"),
            ]
        )
        logger_info.info("Prompt template created.")

        chain = prompt_template | model
        logger_info.info("Chain constructed with model.")

        output = chain.invoke(
            {"user_input": sanitized_question, "chat_history": chat_history}
        )
        logger_info.info("Model executed, raw output received.")

        output = getattr(output, "content", output)

        # if guardrails_check_output:
        #     is_blocked, fallback_out = guardrails_check_output(
        #         sanitized_question, output, logger_info
        #     )
        #     if is_blocked:
        #         return {
        #             "content": fallback_out
        #             or getattr(
        #                 ModelConfig, "BLOCK_MSG", "Sorry, I can’t help with that."
        #             )
        #         }

        return {"content": output}

    except Exception as chatError:
        logger_error.error(
            "Prompt: %s | Settings: %s | Error: %s: %s",
            question,
            config,
            chatError.__class__.__name__,
            str(chatError),
            exc_info=True,
        )
        return {"content": "Something went wrong in the conversation."}


def run_chat(
    config: ModelConfig,
    model: OpenAI,
    logger_info: Logger,
    logger_error: Logger,
    question: str,
    system_prompt: str = "",
    messages: list[BaseMessage] = [],
    guardrails_check_input: bool = True,
    guardrails_check_output: bool = True,
) -> dict:
    """
    Runs a chat interaction using OpenAI vanilla and NeMo guardrails for input and output safety, returns the model's output.

    Args:
        config: The model configuration object.
        question (str): The user's input question.
        logger_info: The logger instance for logging info events.
        logger_error: The logger instance for logging error events.
        model: The OpenAI model instance.
        system_prompt (str, optional): The system prompt for the model.
        chat_history (list[BaseMessage], optional): The chat history messages.
        guardrails_check_input (bool, optional): Whether to apply input guardrails.
        guardrails_check_output (bool, optional): Whether to apply output guardrails.

    Returns:
        dict: A dictionary with keys 'content' (str) and 'error' (str or None).
    """
    try:
        logger_info.info("Starting chat call using Vanilla OpenAI.")

        sanitized_question = question

        # if guardrails_check_input:
        #     blocked, sanitized_question = guardrails_check_input(
        #         question,
        #         logger_info,
        #         lambda: _attempt_input_redirect_openai(
        #             model, system_prompt, question, logger_info
        #         ),
        #         config,
        #     )

        #     if blocked:
        #         return {"content": sanitized_question}

        # else:
        #     sanitized_question = question

        response = model.responses.create(
            model=model.model_name,
            input=[{"role": "system", "content": system_prompt}]
            + messages
            + [{"role": "user", "content": sanitized_question}],
            temperature=model.temperature,
            max_output_tokens=model.max_tokens,
            top_p=model.top_p,
        )

        # if guardrails_check_output:
        #     is_blocked, fallback_out = guardrails_check_output(
        #         sanitized_question, response.output_text, logger_info
        #     )
        #     if is_blocked:
        #         return {
        #             "content": fallback_out
        #             or getattr(
        #                 ModelConfig, "BLOCK_MSG", "Sorry, I can’t help with that."
        #             )
        #         }

        # Log successful interaction
        logger_info.info(
            "Prompt: %s | Model: %s | Temp: %s | Tokens: %s | Top_p: %s | Reply: %s",
            question,
            model.model_name,
            model.temperature,
            model.max_tokens,
            model.top_p,
            response.output_text,
        )

        return {"content": response.output_text}

    except OpenAIError as e:
        # API-specific error (like invalid key or wrong model)
        logger_error.error("OpenAIError - Prompt: %s | Error: %s", question, str(e))
        return {"content": " Sorry, an OpenAI error occurred.", "error": str(e)}

    except Exception as e:
        # Catch any other errors (network, runtime, etc.)
        logger_error.exception("Unexpected error during request: %s", question)
        return {"content": " An unexpected error occurred.", "error": str(e)}


REWRITE_INSTRUCTIONS = (
    "You are ProjectLens, an insurance assistant. The user's message may be out of scope. "
    "Your job is to rewrite the user's message so that it fits within insurance topics. (coverage, claims, billing, policy documents, quotes, "
    "Lloyd's/reinsurance/underwriting)"
    "If you cannot rewrite it to fit within insurance topics, then respond with a brief, friendly message that either (a) asks a clarifying question "
    "or (b) politely decline and list relevant insurance topics "
    "you can help with. Never answer non-insurance requests. Keep it to 1–2 sentences."
)


def _attempt_input_redirect_langchain(
    model: BaseChatModel,
    system_prompt: str,
    user_text: str,
    logger: Logger,
) -> str:
    """
    Attempts a single **input redirect** using the LangChain model.

    Produces a short, friendly assistant **reply** that brings the user
    back into the insurance scope: either ask a clarifying question or
    politely decline and list relevant insurance topics. Never answer the
    out-of-scope request itself.

    Args:
        model (BaseChatModel): LangChain chat model to invoke.
        system_prompt (str): Base system prompt for your assistant.
        user_text (str): Original user message (blocked as S24).
        logger (Logger): Logger for audit/debug messages.

    Returns:
        str: Redirect reply; empty string on failure.
    """
    try:
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", (system_prompt or "") + REWRITE_INSTRUCTIONS),
                ("user", "User message:\n{ux}\n\nReturn the assistant reply only."),
            ]
        )
        chain = prompt | model
        out = chain.invoke({"ux": user_text})
        return (getattr(out, "content", out) or "").strip()
    except Exception as e:
        logger.info("Input redirect (LangChain) failed: %s", e)
        return ""


def _attempt_input_redirect_openai(
    client: OpenAI,
    system_prompt: str,
    user_text: str,
    logger: Logger,
) -> str:
    """
    Attempts a single **input redirect** using the OpenAI Responses API.

    Produces a short, friendly assistant **reply** that keeps the conversation
    within insurance scope (clarify or decline with guidance). Never answer the
    out-of-scope request itself.

    Args:
        client (OpenAI): Initialized OpenAI client.
        system_prompt (str): Base system prompt for your assistant.
        user_text (str): Original user message (blocked as S24).
        logger (Logger): Logger for audit/debug messages.

    Returns:
        str: Redirect reply; empty string on failure.
    """
    try:
        resp = client.responses.create(
            model=ModelConfig.MODEL,
            input=[
                {
                    "role": "system",
                    "content": (system_prompt or "") + REWRITE_INSTRUCTIONS,
                },
                {
                    "role": "user",
                    "content": f"User message:\n{user_text}\n\nReturn the assistant reply only.",
                },
            ],
            temperature=0.2,
            max_output_tokens=200,
        )
        return (resp.output_text or "").strip()
    except Exception as e:
        logger.info("Input redirect (OpenAI) failed: %s", e)
        return ""


def check_tone(
    reply: str,
    models: dict,
    persona: Persona | None,
    messages: list[BaseMessage] = [],
) -> str:
    """
    LLM-based tone check of assistan's reply

    -verify if the reply respects the rules of current voice
    -logs tone fails
    -return the "YES" or "NO" and the rules that weren't respected

    """
    active_persona = persona
    verdict = check_answer_tone(
        model=models.get("low_temp"),
        persona=active_persona,
        answer_text=reply,
        messages=messages,
        answer_function=answer_question,
    )

    try:
        logger_info, _ = get_loggers(LoggerConfig())
        if str(verdict).upper().startswith("NO"):
            logger_info.info(
                "tone_fail | persona=%s | verdict=%s",
                active_persona.value,
                str(verdict)[:300],
            )
        else:
            logger_info.info("tone_pass | persona=%s", active_persona.value)
    except Exception:
        pass

    return verdict
