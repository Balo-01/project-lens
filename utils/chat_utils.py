from openai import OpenAIError, OpenAI
from dotenv import load_dotenv, find_dotenv, dotenv_values
from pathlib import Path

import os

from scripts.chat_ai.chat_service import ChatRequest, run_chat
from scripts.chat_ai.openai_client import create_client
from scripts.langchain_chatbot_script.logging_setup import get_logger
from scripts.langchain_chatbot_script.chat_service import create_chatbot, ModelConfig, PromptConfig
from scripts.langchain_chatbot_script.config import LoggerConfig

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

# 5) Helpful debug (masked)
if openai_api_key:
    masked = openai_api_key[:8] + "..." + openai_api_key[-6:]
    print(f"Using OPENAI_API_KEY from: {dotenv_path} -> {masked}")
else:
    raise AssertionError(f"OPENAI_API_KEY not found in .env at {dotenv_path}")

MODEL_OPTION = "LANGCHAIN" # "VANILLA" or "LANGCHAIN"

openai_client = None
prompt_cfg = None
logger_cfg = None
langchain_chatbot = None

def process_question(question: str) -> str:

    global openai_client, prompt_cfg, logger_cfg, langchain_chatbot

    if not prompt_cfg:
        prompt_cfg = PromptConfig()

    if not logger_cfg:
        logger_cfg = LoggerConfig()

    if MODEL_OPTION == "VANILLA":

        if not openai_client:
            openai_client =  create_client(openai_api_key)

        req = ChatRequest(user_input=question)

        lg = get_logger(logger_cfg)

        result = run_chat(openai_client, lg, lg, req)
        result = result["reply"]

    elif MODEL_OPTION == "LANGCHAIN": 
        global langchain_chatbot
        if langchain_chatbot is None:
            model_cfg = ModelConfig()
            langchain_chatbot = create_chatbot(model_cfg, prompt_cfg, logger_cfg)

        result = langchain_chatbot(question)
        result = result["reply"]

    return result