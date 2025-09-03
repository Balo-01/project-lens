from __future__ import annotations

import os
import streamlit as st
from typing import Union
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
            return result["reply"]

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
        # Log entry point into the chat call
        logger_info.info("Starting chat call using LangChain.")

        # Helper to decide if NeMo guardrails flagged content as blocked
        def _blocked(res) -> bool:
            if not res or not getattr(res, "response", None):
                return False
            txt = (res.response[0].get("content") or "").strip().lower()
            return txt == "yes" or ("sorry" in txt and ("can't" in txt or "cannot" in txt) and "respond" in txt)

        # Build the prompt template with system, chat history, and user input
        prompt_template = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder("chat_history"),
            ("user", "{user_input}")
        ])
        logger_info.info("Prompt template created.")

        # Run input guardrails to check the raw question
        _in = _NEMO.generate(
            messages=[{"role": "user", "content": question}],
            options={"rails": ["input"]}
        )
        logger_info.info("Input guardrails checked.")
        if _blocked(_in):
            logger_info.info("Input was blocked by guardrails.")
            return {"content": _BLOCK_MSG}

        # If not blocked, extract the sanitized user question
        sanitized_question = _in.response[0]["content"] if _in.response else question
        logger_info.info("Sanitized question: %s", sanitized_question)

        # Combine prompt template and model into a chain
        chain = prompt_template | model
        logger_info.info("Chain constructed with model.")

        # Run the chain with sanitized input and history
        output = chain.invoke({
            "user_input": sanitized_question,
            "chat_history": chat_history
        })
        logger_info.info("Model executed, raw output received.")

        # Extract model reply text
        model_text = getattr(output, "content", output)

        # Run output guardrails to check the model reply
        _out = _NEMO.generate(
            messages=[
                {"role": "user", "content": sanitized_question},
                {"role": "assistant", "content": model_text},
            ],
            options={"rails": ["output"]}
        )
        logger_info.info("Output guardrails checked.")
        if _blocked(_out):
            logger_info.info("Output was blocked by guardrails")
            return {"content": _BLOCK_MSG}

        # Helper to normalize output into plain text
        def _to_text(x):
            if hasattr(x, "content"):
                return x.content
            if isinstance(x, dict) and "content" in x:
                return x["content"]
            return str(x)

        model_text = _to_text(output)
        logger_info.info("Returning final safe output.")

        return {"content": model_text}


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
        user_input: str, 
        system_prompt: str = "", 
        messages: list[BaseMessage] = []) -> dict:
    """ 
    Sends a chat completion request using the OpenAI client and returns the reply and error (if any).

    Args:
        client: The OpenAI client instance.
        logger: The logger instance for logging events.
        config: The model configuration or config object.
        user_input: The user's input message.
        system_prompt: The system prompt to guide the model's behavior.
        messages: The chat history messages.

    Returns:
        dict: A dictionary with keys 'reply' (str) and 'error' (str or None).
    """
    try:

        logger_info.info("Sending config: %s", config)
        # Call the OpenAI API with the request parameters
        response = client.responses.create(
            model = config.MODEL,
            input = [{"role": "system", "content": system_prompt}] + messages + [{"role": "user", "content": user_input}],
            temperature = config.TEMPERATURE,
            max_output_tokens = config.MAX_TOKENS,
            top_p = config.TOP_P,
        )

        # Extract the model's reply text
        reply = response.output_text

        # Log successful interaction
        logger_info.info(
            "Prompt: %s | Model: %s | Temp: %s | Tokens: %s | Top_p: %s | "
            "Frequency penalty: %s | Presence penalty: %s | Reply: %s",
            user_input, config.MODEL, config.TEMPERATURE, config.MAX_TOKENS,
            config.TOP_P, reply
        )

        return {"reply": reply, "error": None}

    except OpenAIError as e:
        # API-specific error (like invalid key or wrong model)
        logger_error.error("OpenAIError - Prompt: %s | Error: %s", user_input, str(e))
        return {"reply": " Sorry, an OpenAI error occurred.", "error": str(e)}

    except Exception as e:
        # Catch any other errors (network, runtime, etc.)
        logger_error.exception("Unexpected error during request: %s", user_input)
        return {"reply": " An unexpected error occurred.", "error": str(e)}
