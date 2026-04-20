from __future__ import annotations

import streamlit as st
from logging import Logger
from openai import OpenAIError
from typing import Optional, Any
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.language_models.chat_models import BaseChatModel
from langchain.agents import initialize_agent, AgentType
from langchain_core.messages import BaseMessage
from langchain.tools import tool

from utils.prompt_router import check_question_domain
from utils.tone_checker import check_answer_tone
from utils.prompt_utils import Persona


from utils.logging_setup import get_loggers
from config.config import ModelConfig, LoggerConfig
from config.paths import POLICIES_CSV
import json
from services.llm_service import get_llm_service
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
    model: dict[str, Any] | BaseChatModel | None,
    system_prompt: str = "",
    messages: Optional[list[BaseMessage]] = None,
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
    if messages is None:
        messages = []

    try:
        if isinstance(model, dict):
            runtime_model = model
        elif model is None:
            runtime_model = _config_to_runtime_settings(ModelConfig)
        else:
            runtime_model = _config_to_runtime_settings(ModelConfig)
            runtime_model["option"] = "LANGCHAIN"
            runtime_model["_langchain_model"] = model

        if runtime_model.get("option") == "VANILLA":
            result = run_chat(
                model_settings=runtime_model,
                logger_info=logger_info,
                logger_error=logger_error,
                question=question,
                system_prompt=system_prompt,
                messages=messages,
            )
        else:
            result = run_chat_langchain(
                model_settings=runtime_model,
                logger_info=logger_info,
                logger_error=logger_error,
                question=question,
                system_prompt=system_prompt,
                chat_history=messages,
            )

        return result["content"]

    except OpenAIError as e:
        logger_error.error("Error processing question (OpenAI): %s", str(e), exc_info=True)
        return "An error occurred while processing your question."
    except KeyError as e:
        logger_error.error("Error processing question (missing key): %s", str(e), exc_info=True)
        return "An error occurred while processing your question."
    except (TypeError, ValueError) as e:
        logger_error.error("Error processing question (type/value): %s", str(e), exc_info=True)
        return "An error occurred while processing your question."
    except AttributeError as e:
        logger_error.error("Error processing question (attribute): %s", str(e), exc_info=True)
        return "An error occurred while processing your question."


def process_question(
    question: str,
    models: dict,
    system_prompt: str = "",
    messages: Optional[list[BaseMessage]] = None,
) -> str:
    if messages is None:
        messages = []
    # 1. Check if the question is related to insurance domain
    domain_check_response = check_question_domain(
        models.get("low_temp"), question, messages, answer_function=answer_question
    )
    # 2. If not NO, answer the question using the model and system prompt
    if domain_check_response.lower() == "no":
        return "I'm sorry, I can only answer questions related to insurance."
    return answer_question(question, models.get("basic"), system_prompt, messages)


def init_chatbot(
    mcnf: ModelConfig = ModelConfig,
    place: str = "basic",
    api_key: str | None = None,
) -> dict[str, Any] | BaseChatModel:
    """
    Initializes and stores a chatbot model in the Streamlit session state.

    Args:
        mcnf (ModelConfig, optional): The model configuration to use.
        place (str, optional): The key under which to store the model.
            If '' - it will not save in st.session_state.

    Returns:
        None
    """
    logger_info, _ = get_loggers(LoggerConfig())
    logger_info.info("Initializing chatbot with option: %s", mcnf.OPTION)

    if not api_key:
        raise ValueError("api_key is required for init_chatbot")

    if mcnf.OPTION == "VANILLA":
        model_obj: dict[str, Any] | BaseChatModel = _config_to_runtime_settings(mcnf)
    else:
        model_obj = get_llm_service().get_langchain_chat_model(
            model=mcnf.MODEL,
            temperature=mcnf.TEMPERATURE,
            max_tokens=mcnf.MAX_TOKENS,
            top_p=mcnf.TOP_P,
    )

    if place != "":
        if "models" not in st.session_state:
            st.session_state.models = {place: model_obj}
        else:
            st.session_state.models[place] = model_obj

    return model_obj

def run_chat_langchain(
    model_settings: dict[str, Any] | BaseChatModel | None,
    logger_info: Logger,
    logger_error: Logger,
    question: str,
    system_prompt: str = "",
    chat_history: list[BaseMessage] | None = None,
) -> dict[str, Any]:
    """
    Executes a chat request via a LangChain agent with tool support.

    The model can be provided directly, via settings dict, or built dynamically
    from runtime configuration. The agent runs the given question (optionally
    prefixed with a system prompt) and returns the response.

    All errors are logged and a fallback response is returned.
    """
    try:
        logger_info.info("Starting chat call using LangChain agent with tools.")
        llm_service = get_llm_service()

        if isinstance(model_settings, BaseChatModel):
            model = model_settings
        elif isinstance(model_settings, dict) and model_settings.get("_langchain_model"):
            model = model_settings["_langchain_model"]
        else:
            settings = model_settings if isinstance(model_settings, dict) else _config_to_runtime_settings(ModelConfig)
            model = llm_service.get_langchain_chat_model(
                model=settings.get("model"),
                temperature=settings.get("temperature"),
                max_tokens=settings.get("max_tokens"),
                top_p=settings.get("top_p"),
            )

        agent = initialize_agent(
            tools,
            model,
            agent=AgentType.OPENAI_FUNCTIONS,
            verbose=True,
        )

        input_text = question
        if system_prompt:
            input_text = f"{system_prompt}\n{question}"

        output = agent.run(input_text)
        logger_info.info("Agent executed, output: %s", output)

        return {"content": output}

    except OpenAIError as chatError:
        logger_error.error(
            "Prompt: %s | OpenAI error: %s: %s",
            question,
            chatError.__class__.__name__,
            str(chatError),
            exc_info=True,
        )
        return {"content": "Something went wrong in the conversation."}
    except RuntimeError as chatError:
        logger_error.error(
            "Prompt: %s | Runtime error: %s: %s",
            question,
            chatError.__class__.__name__,
            str(chatError),
            exc_info=True,
        )
        return {"content": "Something went wrong in the conversation."}
    except (TypeError, ValueError) as chatError:
        logger_error.error(
            "Prompt: %s | Type/Value error: %s: %s",
            question,
            chatError.__class__.__name__,
            str(chatError),
            exc_info=True,
        )
        return {"content": "Something went wrong in the conversation."}
    except AttributeError as chatError:
        logger_error.error(
            "Prompt: %s | Error: %s: %s",
            question,
            chatError.__class__.__name__,
            str(chatError),
            exc_info=True,
        )
        return {"content": "Something went wrong in the conversation."}

def run_chat(
    model_settings: dict[str, Any],
    logger_info: Logger,
    logger_error: Logger,
    question: str,
    system_prompt: str = "",
    messages: Optional[list[BaseMessage]] = None,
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

    Returns:
        dict: A dictionary with keys 'content' (str) and 'error' (str or None).
    """


    # Compose system prompt with extra instructions for function calling
    if messages is None:
        messages = []
    llm_service = get_llm_service()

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
                    except json.JSONDecodeError as ex:
                        logger_info.error("[run_chat] Failed to decode function arguments JSON: %s", ex)
                        args = {}
                    except TypeError as ex:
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
                        except json.JSONDecodeError as ex:
                            logger_info.error("[run_chat] Error decoding fallback JSON output: %s", ex)
                            final_text = result or "Sorry, I could not generate a response."
                        except (TypeError, AttributeError) as ex:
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

    except OpenAIError as e:
        logger_error.error("[run_chat] OpenAIError - Prompt: %s | Error: %s", question, str(e))
        return {"content": " Sorry, an OpenAI error occurred.", "error": str(e)}

    except KeyError as e:
        logger_error.exception("[run_chat] Missing expected key while processing request: %s", question)
        return {"content": " An unexpected error occurred.", "error": f"{e.__class__.__name__}: {e}"}
    except (TypeError, ValueError) as e:
        logger_error.exception("[run_chat] Invalid data type/value while processing request: %s", question)
        return {"content": " An unexpected error occurred.", "error": f"{e.__class__.__name__}: {e}"}
    except AttributeError as e:
        logger_error.exception("[run_chat] Missing expected attribute while processing request: %s", question)
        return {"content": " An unexpected error occurred.", "error": f"{e.__class__.__name__}: {e}"}
    except RuntimeError as e:
        logger_error.exception("[run_chat] Runtime error while processing request: %s", question)
        return {"content": " An unexpected error occurred.", "error": f"{e.__class__.__name__}: {e}"}

REWRITE_INSTRUCTIONS = (
    "You are ProjectLens, an insurance assistant. The user's message may be out of scope. "
    "Your job is to rewrite the user's message so that it fits within insurance topics. (coverage, claims, billing, policy documents, quotes, "
    "Lloyd's/reinsurance/underwriting)"
    "If you cannot rewrite it to fit within insurance topics, then respond with a brief, friendly message that either (a) asks a clarifying question "
    "or (b) politely decline and list relevant insurance topics "
    "you can help with. Never answer non-insurance requests. Keep it to 1–2 sentences."
)


def _attempt_input_redirect_langchain(
    model: dict[str, Any] | BaseChatModel | None,
    system_prompt: str,
    user_text: str,
    logger: Logger,
) -> str:
    """
    Attempts an input redirect using a LangChain model.

    Produces a short reply that steers the user back to supported topics
    without answering the out-of-scope request. The model can be provided
    directly, via config dict, or built dynamically from runtime settings.

    Returns the redirect message or an empty string on failure.
    """
    try:
        llm_service = get_llm_service()
        if isinstance(model, BaseChatModel):
            lc_model = model
        elif isinstance(model, dict) and model.get("_langchain_model"):
            lc_model = model["_langchain_model"]
        else:
            settings = model if isinstance(model, dict) else _config_to_runtime_settings(ModelConfig)
            lc_model = llm_service.get_langchain_chat_model(
                model=settings.get("model"),
                temperature=settings.get("temperature"),
                max_tokens=settings.get("max_tokens"),
                top_p=settings.get("top_p"),
            )

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", (system_prompt or "") + REWRITE_INSTRUCTIONS),
                ("user", "User message:\n{ux}\n\nReturn the assistant reply only."),
            ]
        )
        chain = prompt | lc_model
        out = chain.invoke({"ux": user_text})
        return (getattr(out, "content", out) or "").strip()
    except RuntimeError as e:
        logger.info("Input redirect (LangChain) runtime error: %s", e)
        return ""
    except (TypeError, ValueError) as e:
        logger.info("Input redirect (LangChain) type/value error: %s", e)
        return ""
    except AttributeError as e:
        logger.info("Input redirect (LangChain) failed: %s", e)
        return ""


def _attempt_input_redirect_openai(
    model: dict[str, Any] | BaseChatModel | None,
    system_prompt: str,
    user_text: str,
    logger: Logger,
) -> str:
    """
    Attempts an input redirect using the centralized OpenAI LLM service.

    Produces a short reply that steers the user back to supported topics
    without answering the out-of-scope request. The model is selected from
    input settings or defaults.

    Returns the redirect message or an empty string on failure.
    """
    try:
        llm_service = get_llm_service()
        if isinstance(model, dict):
            model_name = model.get("model", ModelConfig.MODEL)
        else:
            model_name = ModelConfig.MODEL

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
    except OpenAIError as e:
        logger.info("Input redirect (OpenAI) API error: %s", e)
        return ""
    except (TypeError, ValueError) as e:
        logger.info("Input redirect (OpenAI) type/value error: %s", e)
        return ""
    except AttributeError as e:
        logger.info("Input redirect (OpenAI) failed: %s", e)
        return ""


def check_tone(
    reply: str,
    models: dict,
    persona: Persona | None,
    messages: Optional[list[BaseMessage]] = None,
) -> str:
    """
    LLM-based tone check of assistan's reply

    -verify if the reply respects the rules of current voice
    -logs tone fails
    -return the "YES" or "NO" and the rules that weren't respected

    """
    if messages is None:
        messages = []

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
    except (AttributeError, TypeError):
        pass

    return verdict
