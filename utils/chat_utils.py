from __future__ import annotations

import os
import streamlit as st

from logging import Logger
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import BaseMessage
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel
from typing import Union


from utils.logging_setup import get_loggers
from config.config import ModelConfig, LoggerConfig


load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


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
        return result.content
    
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
        logger_info.info('Made chabot call using Langchain')

        prompt_template = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder("chat_history"),
            ("user", "{user_input}")
        ])

        chain = prompt_template | model

        output = chain.invoke({
            "user_input": question,
            "chat_history": chat_history
        })

        return output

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
        # logger_info.info(
        #     "Prompt: %s | Model: %s | Temp: %s | Tokens: %s | Top_p: %s | "
        #     "Frequency penalty: %s | Presence penalty: %s | Reply: %s",
        #     user_input, config.MODEL, config.TEMPERATURE, config.MAX_TOKENS,
        #     config.TOP_P, reply
        # )
        logger_info.info(
            "Prompt: %s | Model: %s | Temp: %s | Tokens: %s | Top_p: %s |  Reply: %s",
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
