from __future__ import annotations

import os
import streamlit as st
from typing import Union, Tuple
from logging import Logger
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import BaseMessage
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel
from nemoguardrails import RailsConfig, LLMRails

from utils.logging_setup import get_loggers
from config.config import ModelConfig, LoggerConfig

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY 
        
_NEMO = LLMRails(RailsConfig.from_path("config/config_guardrails"))
_BLOCK_MSG = "I can’t help with that. Please try a safer or different request."

print("Initialised _NEMO")

# Helper to decide if NeMo guardrails flagged content as blocked
def _blocked(res) -> bool:
    if not res or not getattr(res, "response", None):
        return False
    txt = (res.response[0].get("content") or "").strip().lower()
    # NeMo self-checks answer strictly "Yes"/"No"; also allow a generic refusal pattern
    return txt == "yes" or ("sorry" in txt and ("can't" in txt or "cannot" in txt) and "respond" in txt)

# Helper to normalize output into plain text
def _to_text(x):
    if hasattr(x, "content"):
        return x.content
    if isinstance(x, dict) and "content" in x:
        return x["content"]
    return str(x)

def guardrails_check_input(question: str, logger: Logger) -> Tuple[bool, str]:
    """
    Run NeMo input rails. 
    Returns (blocked, sanitized_question). 
    Current self-check rails are decision-only, so we keep the original question.
    """
    res = _NEMO.generate(
        messages=[{"role": "user", "content": question}],
        options={"rails": ["input"]}
    )
    is_blocked = _blocked(res)
    logger.info("Input guardrails checked. Blocked: %s", is_blocked)

    # If you later add a sanitize flow that rewrites the input, you can optionally
    # replace the line below with logic to adopt the rewrite.
    sanitized = question

    if not is_blocked:
        logger.info("Sanitized question: %s", sanitized)

    return is_blocked, sanitized

def guardrails_check_output(user_text: str, reply: str, logger: Logger) -> bool:
    """
    Run NeMo output rails.
    Returns True if output should be blocked.
    """
    res = _NEMO.generate(
        messages=[
            {"role": "user", "content": user_text},
            {"role": "assistant", "content": reply},
        ],
        options={"rails": ["output"]}
    )
    is_blocked = _blocked(res)
    logger.info("Output guardrails checked. Blocked: %s", is_blocked)

    return is_blocked

def process_question(question: str, model: Union[BaseChatModel, OpenAI], system_prompt: str="", messages: list[BaseMessage] = []) -> str:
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

        if ModelConfig.OPTION == "VANILLA":
            result = run_chat(model, logger_info, logger_error, ModelConfig, question, system_prompt, messages)
            return result["content"]

        # LANGCHAIN path
        result = run_chat_langchain(ModelConfig, question, logger_info, logger_error, model, system_prompt, messages)
        return result['content']
    
    except Exception as e:
        logger_error.error("Error processing question: %s", str(e), exc_info=True)
        return "An error occurred while processing your question."

def init_chatbot(mcnf: ModelConfig = ModelConfig, place: str ="basic"):
    """
        Initializes and stores a chatbot model in the Streamlit session state.

        Args:
            mcnf (ModelConfig, optional): The model configuration to use.
            place (str, optional): The key under which to store the model.

        Returns:
            None
        """
    print("Initializing chatbot with option:", mcnf.OPTION)

    if mcnf.OPTION == "VANILLA":
        model = OpenAI(api_key=OPENAI_API_KEY)

    else:
        model = init_chat_model(
            model=mcnf.MODEL,
            model_provider=mcnf.MODEL_PROVIDER,
            api_key=OPENAI_API_KEY,
            temperature=mcnf.TEMPERATURE,
            max_tokens=mcnf.MAX_TOKENS,
            top_p=mcnf.TOP_P,  
        )

    if "models" not in st.session_state:
        st.session_state.models= {
            place: model
        }
    else:
        st.session_state.models[place] = model


def run_chat_langchain(
        config: ModelConfig, 
        question: str, 
        logger_info: Logger,
        logger_error: Logger,
        model: Union[BaseChatModel, OpenAI], 
        system_prompt: str = "", 
        chat_history: list[BaseMessage] = []) -> any:
    """
        Runs a chat interaction using LangChain, returning the model's output.

        Args:
            config: The model configuration object.
            question (str): The user's input question.
            logger: The logger instance for logging events.
            model: The LangChain model instance.
            system_prompt (str, optional): The system prompt for the model.
            chat_history (list[BaseMessage], optional): The chat history messages.

        Returns:
            Any: The model's output or an error message.
        """
    try:
        logger_info.info("Starting chat call using LangChain.")

        blocked, sanitized_question = guardrails_check_input(question, logger_info)
        if blocked: return {"content": _BLOCK_MSG}

        # Build the prompt template with system, chat history, and user input
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder("chat_history"),
            ("user", "{user_input}")
        ])
        logger_info.info("Prompt template created.")

        # Combine prompt template and model into a chain
        chain = prompt_template | model
        logger_info.info("Chain constructed with model.")

        # Run the chain with sanitized input and history
        output = chain.invoke({
            "user_input": sanitized_question,
            "chat_history": chat_history
        })
        logger_info.info("Model executed, raw output received.")

        output = getattr(output, "content", output)

        if guardrails_check_output(sanitized_question, output, logger_info):
            return {"content": _BLOCK_MSG}

        return {"content": output}


    except Exception as chatError:
        logger_error.error("Prompt: %s | Settings: %s | Error: %s: %s",
                     question,
                     config,
                     chatError.__class__.__name__,
                     str(chatError), exc_info=True)
        return {"content":"Something went wrong in the conversation."}


def run_chat(
        client: OpenAI, 
        logger_info: Logger, 
        logger_error: Logger, 
        config: ModelConfig, 
        question: str, 
        system_prompt: str = "", 
        messages: list[BaseMessage] = []) -> dict:
    """ 
    Sends a chat completion request using the OpenAI client and returns the reply and error (if any).

    Args:
        client: The OpenAI client instance.
        logger: The logger instance for logging events.
        config: The model configuration or config object.
        question: The user's input message.
        system_prompt: The system prompt to guide the model's behavior.
        messages: The chat history messages.

    Returns:
        dict: A dictionary with keys 'content' (str) and 'error' (str or None).
    """
    try:
        logger_info.info("Starting chat call using Vanilla OpenAI.")

        blocked, sanitized_question = guardrails_check_input(question, logger_info)
        if blocked: return {"content": _BLOCK_MSG}

        response = client.responses.create(
            model = config.MODEL,
            input = [{"role": "system", "content": system_prompt}] + messages + [{"role": "user", "content": sanitized_question}],
            temperature = config.TEMPERATURE,
            max_output_tokens = config.MAX_TOKENS,
            top_p = config.TOP_P,
        )

        if guardrails_check_output(sanitized_question, response.output_text, logger_info):
            return {"content": _BLOCK_MSG}

        return {"content": response.output_text}

    except OpenAIError as e:
        # API-specific error (like invalid key or wrong model)
        logger_error.error("OpenAIError - Prompt: %s | Error: %s", question, str(e))
        return {"content": " Sorry, an OpenAI error occurred.", "error": str(e)}

    except Exception as e:
        # Catch any other errors (network, runtime, etc.)
        logger_error.exception("Unexpected error during request: %s", question)
        return {"content": " An unexpected error occurred.", "error": str(e)}
