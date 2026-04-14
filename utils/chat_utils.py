from __future__ import annotations

import streamlit as st
from logging import Logger
from typing import Any

from langchain_core.messages import BaseMessage
from langchain.tools import tool


from utils.prompt_router import check_question_domain
from utils.tone_checker import check_answer_tone
from utils.prompt_utils import Persona


from utils.logging_setup import get_loggers
from config.config import ModelConfig, LoggerConfig
from config.paths import ENV_FILE, POLICIES_CSV
import json
from services.llm_service import llm_service
TOOLS = [
    {
        "type": "function",
        "name": "get_policy_details",
        "description": "Get all details about an insurance policy by its policy_id.",
        "parameters": {
            "type": "object",
            "properties": {
                "policy_id": {
                    "type": "string",
                    "description": "The unique policy identifier (e.g., POL-0004)"
                }
            },
            "required": ["policy_id"],
            "additionalProperties": False
        }
    }
]

@tool
def get_policy_details(policy_id: str) -> str:
    """
    Get all details about an insurance policy by its policy_id.
    Returns a JSON string with policy_number, status, and claims.
    """
    import csv
    logger_info, logger_error = get_loggers(LoggerConfig())
    logger_info.info('debug:sunt in policy details')
    with open(POLICIES_CSV) as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["policy_number"] == policy_id:
                return json.dumps({
                    "policy_number": row["policy_number"],
                    "status": row["policy_status"],
                    "claims": row["claims"]
                })
    return json.dumps({"error": "Policy not found."})


tools = [get_policy_details]

def _config_to_runtime_settings(mcnf: type[ModelConfig] | ModelConfig) -> dict[str, Any]:
    """
    Converts a config class/object into a lightweight runtime settings dict.
    """
    return {
        "model": mcnf.MODEL,
        "temperature": mcnf.TEMPERATURE,
        "max_tokens": mcnf.MAX_TOKENS,
        "top_p": mcnf.TOP_P,
        "provider": getattr(mcnf, "MODEL_PROVIDER", "openai"),
        "option": getattr(mcnf, "OPTION", "VANILLA"),
    }

def answer_question(
    question: str,
    model: dict[str, Any] | None,
    system_prompt: str = "",
    messages: list[BaseMessage] = [],
) -> str:
    """
    Processes a user question using the selected model and system prompt, returning the chatbot's reply.

    Args:
        question (str): The user's input question.
        model: The model instance to use for generating a response.
        system_prompt (str): The system prompt to guide the model's behavior.
        messages (list): The chat history messages.

    Returns:
        str: The chatbot's reply to the question.
    """
    logger_info, logger_error = get_loggers(LoggerConfig())

    try:
        result = run_chat(
            model_settings=model or _config_to_runtime_settings(ModelConfig),
            logger_info=logger_info,
            logger_error=logger_error,
            question=question,
            system_prompt=system_prompt,
            messages=messages,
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
) -> dict[str, Any]:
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

    model_settings = _config_to_runtime_settings(mcnf)

    if place != "":
        if "models" not in st.session_state:
            st.session_state.models = {place: model_settings}
        else:
            st.session_state.models[place] = model_settings

    return model_settings

def run_chat(
    model_settings: dict[str, Any],
    logger_info: Logger,
    logger_error: Logger,
    question: str,
    system_prompt: str = "",
    messages: list[BaseMessage] = [],
) -> dict:
    import json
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

    Returns:
        dict: A dictionary with keys 'content' (str) and 'error' (str or None).
    """


    # Compose system prompt with extra instructions for function calling
    system_prompt_extra_guide = (
        system_prompt
        + "If the user asks about an insurance policy, containing the code identifier POL, in that case, always use the get_policy_details function and extract the policy_id from the user's message (e.g., POL-0004). Otherwise, if the POL identifier is missing do not call the function. "
        + "After calling the function, always explain the result to the user in a clear sentence."
    )
    try:
        logger_info.info("[run_chat] Starting chat call using Vanilla OpenAI.")

        # Sanitize user question
        sanitized_question = question
        logger_info.info("[run_chat] Sanitized user question: %s", sanitized_question)

        # Send initial request to OpenAI with tools enabled
        response = llm_service.chat(
            model=model_settings.get("model"),
            messages=[{"role": "system", "content": system_prompt_extra_guide}]
            + messages
            + [{"role": "user", "content": sanitized_question}],
            temperature=model_settings.get("temperature"),
            max_output_tokens=model_settings.get("max_tokens"),
            top_p=model_settings.get("top_p"),
            tools=TOOLS,
            tool_choice="auto",
        )
        logger_info.info("[run_chat] Initial OpenAI response received.")

        # Detect if there are tool-calls in response.output
        tool_calls = [
            call for call in getattr(response, "output", [])
            if getattr(call, "type", None) == "function_call"
        ]
        logger_info.info("[run_chat] Tool calls detected: %d", len(tool_calls))

        # If model requested a function call, execute the function and make a second call to OpenAI
        if tool_calls:
            for call in tool_calls:
                if call.name == "get_policy_details":
                    logger_info.info("[run_chat] Executing get_policy_details function call.")
                    try:
                        args = json.loads(call.arguments or "{}")
                    except Exception as ex:
                        logger_info.error("[run_chat] Failed to parse function arguments: %s", ex)
                        args = {}
                    policy_id = args.get("policy_id", "")
                    logger_info.info("[run_chat] Extracted policy_id: %s", policy_id)

                    result = get_policy_details(policy_id)
                    logger_info.info("[run_chat] Result of get_policy_details: %s", result)

                    # Build a new message history including the function call and its output
                    messages_new = (
                        [{"role": "system", "content": system_prompt_extra_guide}]
                        + messages
                        + [{"role": "user", "content": sanitized_question}]
                        + [{
                            "type": "function_call",
                            "call_id": call.call_id,
                            "name": call.name,
                            "arguments": call.arguments
                        }]
                        + [{
                            "type": "function_call_output",
                            "call_id": call.call_id,
                            "output": result
                        }]
                    )
                    logger_info.info("[run_chat] Sending second request to OpenAI with function output.")

                    response2 = llm_service.chat(
                        model=model_settings.get("model"),
                        messages=messages_new,
                        temperature=model_settings.get("temperature"),
                        max_output_tokens=model_settings.get("max_tokens"),
                        top_p=model_settings.get("top_p"),
                        tools=TOOLS,
                        tool_choice="auto",
                    )
                    logger_info.info("[run_chat] Second OpenAI response received.")

                    # Extract the final text from the model's response
                    final_text = getattr(response2, "output_text", None)
                    logger_info.info("[run_chat] Final text after function call: %s", final_text)
                    if not final_text or not isinstance(final_text, str) or not final_text.strip():
                        # Fallback: format the function output for the user
                        try:
                            details = json.loads(result or "{}")
                            if "error" in details:
                                final_text = "Policy not found. Please check the ID (e.g., POL-0004)."
                            else:
                                final_text = (
                                    f"Policy number: {details.get('policy_number', '-')}, "
                                    f"Status: {details.get('status', '-')}, "
                                    f"Claims: {details.get('claims', '-')}"
                                )
                        except Exception as ex:
                            logger_info.error("[run_chat] Error formatting fallback output: %s", ex)
                            final_text = result or "Sorry, I could not generate a response."

                    logger_info.info(
                        "[run_chat] Prompt: %s | Model: %s | Temp: %s | Tokens: %s | Top_p: %s | Reply: %s",
                        question,
                        model_settings.get("model"),
                        model_settings.get("temperature"),
                        model_settings.get("max_tokens"),
                        model_settings.get("top_p"),
                        final_text,
                    )
                    return {"content": final_text}

        # If no function call, extract the normal model response
        final_text = getattr(response, "output_text", None)
        logger_info.info("[run_chat] Final text (no function call): %s", final_text)
        if not final_text or not isinstance(final_text, str) or not final_text.strip():
            final_text = "Sorry, I could not generate a response."

        logger_info.info(
            "[run_chat] Prompt: %s | Model: %s | Temp: %s | Tokens: %s | Top_p: %s | Reply: %s",
            question,
            model_settings.get("model"),
            model_settings.get("temperature"),
            model_settings.get("max_tokens"),
            model_settings.get("top_p"),
            final_text,
        )

        return {"content": final_text}

    except Exception as e:
        logger_error.exception("[run_chat] Unexpected error during request: %s", question)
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
    model: dict[str, Any] | None,
    system_prompt: str,
    user_text: str,
    logger: Logger,
) -> str:
    """
    Compatibility wrapper: route through centralized llm_service.
    """
    return _attempt_input_redirect_openai(model, system_prompt, user_text, logger)



def _attempt_input_redirect_openai(
    model: dict[str, Any] | None,
    system_prompt: str,
    user_text: str,
    logger: Logger,
) -> str:
    """
    Attempts a single input redirect using the centralized llm_service.
    """
    try:
        model_name = (model or {}).get("model", ModelConfig.MODEL)

        resp = llm_service.chat(
            model=model_name,
            messages=[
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
        logger.info("Input redirect failed: %s", e)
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
