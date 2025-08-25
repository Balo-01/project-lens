#from chat_ai.config import settings          # loads API key from .env
from chat_ai.config import openai_api_key          # loads API key from .env
from chat_ai.logging_setup import setup_loggers
from chat_ai.openai_client import create_client
from chat_ai.chat_service import run_chat, ChatRequest

def main():
    # 1. Load API key from .env
    api_key = openai_api_key

    # 2. Set up logging (success + error files)
    success_logger, error_logger = setup_loggers()

    # 3. Create an OpenAI API client
    client = create_client(api_key)

    # 4. Build a request object for the chat
    req = ChatRequest(user_input="Can you describe me Romania?")

    # 5. Send the request through the service
    result = run_chat(client, success_logger, error_logger, req)

    # 6. Print results to console
    print("Reply:", result["reply"])
    print("Error Info:", result["error"])

# This ensures the script only runs when executed directly
if __name__ == "__main__":
    main()
