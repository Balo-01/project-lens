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

from utils.logging_setup import get_loggers
from config.config import ModelConfig, LoggerConfig

from utils.guardrails_utils import guardrails_check_output, guardrails_check_input

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY 
        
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
            result = run_chat(ModelConfig, model, logger_info, logger_error, question, system_prompt, messages)
            return result["content"]

        result = run_chat_langchain(ModelConfig, model, logger_info, logger_error, question, system_prompt, messages)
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
        model: BaseChatModel, 
        logger_info: Logger,
        logger_error: Logger,
        question: str,
        system_prompt: str = "", 
        chat_history: list[BaseMessage] = []) -> dict:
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

        Returns:
            dict: A dictionary with keys 'content' (str) and 'error' (str or None).
        """
    try:
        logger_info.info("Starting chat call using LangChain.")

        blocked, sanitized_question = guardrails_check_input(question, logger_info)
        if blocked: return {"content": ModelConfig.BLOCK_MSG}

        prompt_template = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder("chat_history"),
            ("user", "{user_input}")
        ])
        logger_info.info("Prompt template created.")

        chain = prompt_template | model
        logger_info.info("Chain constructed with model.")

        output = chain.invoke({
            "user_input": sanitized_question,
            "chat_history": chat_history
        })
        logger_info.info("Model executed, raw output received.")

        output = getattr(output, "content", output)

        if guardrails_check_output(sanitized_question, output, logger_info):
            return {"content": ModelConfig.BLOCK_MSG}

        return {"content": output}

    except Exception as chatError:
        logger_error.error("Prompt: %s | Settings: %s | Error: %s: %s",
                     question,
                     config,
                     chatError.__class__.__name__,
                     str(chatError), exc_info=True)
        return {"content":"Something went wrong in the conversation."}

def run_chat(
        config: ModelConfig, 
        model: OpenAI, 
        logger_info: Logger, 
        logger_error: Logger, 
        question: str, 
        system_prompt: str = "", 
        messages: list[BaseMessage] = []) -> dict:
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
    try:
        logger_info.info("Starting chat call using Vanilla OpenAI.")

        blocked, sanitized_question = guardrails_check_input(question, logger_info)
        if blocked: return {"content": ModelConfig.BLOCK_MSG}

        response = model.responses.create(
            model = config.MODEL,
            input = [{"role": "system", "content": system_prompt}] + messages + [{"role": "user", "content": sanitized_question}],
            temperature = config.TEMPERATURE,
            max_output_tokens = config.MAX_TOKENS,
            top_p = config.TOP_P,
        )

        if guardrails_check_output(sanitized_question, response.output_text, logger_info):
            return {"content": ModelConfig.BLOCK_MSG}

        return {"content": response.output_text}

    except OpenAIError as e:
        # API-specific error (like invalid key or wrong model)
        logger_error.error("OpenAIError - Prompt: %s | Error: %s", question, str(e))
        return {"content": " Sorry, an OpenAI error occurred.", "error": str(e)}

    except Exception as e:
        # Catch any other errors (network, runtime, etc.)
        logger_error.exception("Unexpected error during request: %s", question)
        return {"content": " An unexpected error occurred.", "error": str(e)}
