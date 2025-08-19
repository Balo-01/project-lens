# your_app/cli.py
from chat_ai.config import load_api_key
from chat_ai.logging_setup import setup_loggers
from chat_ai.openai_client import create_client
from chat_ai.chat_service import run_chat, ChatRequest

def main():
    api_key = load_api_key()
    success_logger, error_logger = setup_loggers()
    client = create_client(api_key)

    
if __name__ == "__main__":
    main()
