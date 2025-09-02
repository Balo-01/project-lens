from __future__ import annotations

from functools import lru_cache
from dotenv import load_dotenv, find_dotenv, dotenv_values
from pathlib import Path
import os

from scripts.chat_ai.chat_service import run_chat
from scripts.chat_ai.openai_client import create_client
from scripts.langchain_chatbot_script.logging_setup import get_logger
from scripts.langchain_chatbot_script.chat_service import create_chatbot, PromptConfig
from scripts.langchain_chatbot_script.config import LoggerConfig

from config.config import ModelConfig
# 1) Try to find .env starting from the current working dir
dotenv_path = find_dotenv(usecwd=True)

# 2) If not found, try relative to this file (chat_utils.py is in utils/, go one level up)
if not dotenv_path:
    dotenv_path = str(Path(__file__).resolve().parents[1] / ".env")

# 3) Load and override any existing OPENAI_API_KEY in the process
if dotenv_path and Path(dotenv_path).exists():
    load_dotenv(dotenv_path=dotenv_path, override=True)
else:
    raise FileNotFoundError(f".env not found. Tried: {dotenv_path}")

# 4) Read from env, or directly from the file as a fallback
openai_api_key = os.getenv("OPENAI_API_KEY") or dotenv_values(dotenv_path).get("OPENAI_API_KEY")

# 5) Helpful debug
if openai_api_key:
    masked = openai_api_key[:8] + "..." + openai_api_key[-6:]
    print(f"Using OPENAI_API_KEY from: {dotenv_path} -> {masked}")
else:
    raise AssertionError(f"OPENAI_API_KEY not found in .env at {dotenv_path}")

MODEL_OPTION = os.getenv("MODEL_OPTION")  # "VANILLA" or "LANGCHAIN"

# ---- cached singletons (instead of global variables) ----
@lru_cache(maxsize=1)
def get_prompt_cfg() -> PromptConfig:
    return PromptConfig()

@lru_cache(maxsize=1)
def get_logger_cfg() -> LoggerConfig:
    return LoggerConfig()

@lru_cache(maxsize=1)
def get_openai_client():
    return create_client(openai_api_key)

@lru_cache(maxsize=1)
def get_langchain_chatbot():
    return create_chatbot(ModelConfig, get_prompt_cfg(), get_logger_cfg(), get_openai_client())

# ------------------------------------------------------

def process_question(question: str) -> str:

    print(ModelConfig.__dict__)


    if ModelConfig.OPTION == "VANILLA":
        print("Using VANILLA OpenAI")
        client = get_openai_client()
        lg = get_logger(get_logger_cfg())
        result = run_chat(client, lg, ModelConfig, question)
        return result["reply"]

    # LANGCHAIN path
    print("Using Langchain")
    bot = get_langchain_chatbot()
    result = bot(question)
    return result["reply"]
