from __future__ import annotations

from functools import lru_cache
from dotenv import load_dotenv
from openai import OpenAI
import streamlit as st
import os

from scripts.chat_ai.chat_service import run_chat
from utils.logging_setup import get_logger
from scripts.langchain_chatbot_script.chat_service import run_chat_langchain
from langchain.chat_models import init_chat_model
from config.config import ModelConfig, LoggerConfig

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# ---- cached singletons (instead of global variables) ----

@lru_cache(maxsize=1)
def get_logger_cfg() -> LoggerConfig:
    return LoggerConfig()

# ------------------------------------------------------

def process_question(question: str, model) -> str:

    logger = get_logger(get_logger_cfg())

    if ModelConfig.OPTION == "VANILLA":
        result = run_chat(model, logger, ModelConfig, question)
        return result["reply"]

    # LANGCHAIN path
    bot = run_chat_langchain(ModelConfig, question, logger, model)
    return bot.content

def init_chatbot(mcnf = ModelConfig, place="basic"):
    
    print("Initializing chatbot with option:", mcnf.OPTION)

    if mcnf.OPTION == "VANILLA":
        model = OpenAI(api_key=OPENAI_API_KEY)

    else:
        model = init_chat_model(
            model=mcnf.MODEL,
            model_provider=mcnf.MODEL_PROVIDER,
            api_key=OPENAI_API_KEY,
            temperature=mcnf.TEMPERATURE,
            max_output_tokens=mcnf.MAX_TOKENS,
            top_p=mcnf.TOP_P,  
        )

    if "models" not in st.session_state:
        st.session_state.models= {
            place: model
        }
    else:
        st.session_state.models[place] = model
