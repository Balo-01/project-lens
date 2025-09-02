from __future__ import annotations

from functools import lru_cache
from dotenv import load_dotenv
import os

from scripts.chat_ai.chat_service import run_chat
from scripts.chat_ai.openai_client import create_client
from utils.logging_setup import get_logger
from scripts.langchain_chatbot_script.chat_service import create_chatbot


from config.config import ModelConfig, LoggerConfig

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# ---- cached singletons (instead of global variables) ----

@lru_cache(maxsize=1)
def get_logger_cfg() -> LoggerConfig:
    return LoggerConfig()

@lru_cache(maxsize=1)
def get_openai_client():
    return create_client(OPENAI_API_KEY)

@lru_cache(maxsize=1)
def get_langchain_chatbot():
    return create_chatbot(ModelConfig, get_logger_cfg(), get_openai_client())

# ------------------------------------------------------

def process_question(question: str) -> str:

    if ModelConfig.OPTION == "VANILLA":
        print("Using VANILLA OpenAI")
        client = get_openai_client()
        logger = get_logger(get_logger_cfg())
        result = run_chat(client, logger, ModelConfig, question)
        return result["reply"]

    # LANGCHAIN path
    print("Using Langchain")
    logger = get_logger(get_logger_cfg())
    bot = create_chatbot(OPENAI_API_KEY, ModelConfig, question, logger)
    return bot.content
