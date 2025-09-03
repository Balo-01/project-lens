from __future__ import annotations
import os
from dotenv import load_dotenv

# OpenAI client (used if ModelConfig.OPTION == "VANILLA")
from openai import OpenAI

# LangChain chat model initialization (used if not VANILLA)
from langchain.chat_models import init_chat_model

# Your project configuration object
from config.config import ModelConfig

# PersonaSession wraps the conversation, manages personas, and calls process_question
from utils.persona_session import PersonaSession

# Load environment variables from .env file (e.g., OPENAI_API_KEY)
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

def _make_model():
    """
    Create and return the model instance depending on configuration.
    - If ModelConfig.OPTION == "VANILLA", create a raw OpenAI client.
    - Otherwise, initialize a LangChain chat model.
    """
    if ModelConfig.OPTION == "VANILLA":
        if not OPENAI_API_KEY:
            raise RuntimeError("OPENAI_API_KEY missing")
        return OpenAI(api_key=OPENAI_API_KEY)

    # LangChain path – uses your model provider settings
    return init_chat_model(
        model=ModelConfig.MODEL,
        model_provider=ModelConfig.MODEL_PROVIDER,
        api_key=OPENAI_API_KEY,
        temperature=ModelConfig.TEMPERATURE,
        max_tokens=ModelConfig.MAX_TOKENS,
        top_p=ModelConfig.TOP_P,
    )

def main():
    """
    Command-line interface for testing persona-aware conversations.
    - Initializes the model and PersonaSession.
    - Loops, reading user input from stdin.
    - Handles persona commands (status/switch) and normal conversation.
    """

    # Create model instance
    model = _make_model()

    # Default system prompt used in your Streamlit app
    system_prompt = (
        "Your name is ProjectLens. "
        "You are a friendly and helpful insurance assistant. "
        "Respond in a friendly, clear and concise manner. "
        "Behavior: Only answer when you're confident. "
        "Do not make up facts or invent information. "
        "If not sure, admit that you don't know and ask more questions."
    )

    # Create a PersonaSession instance
    session = PersonaSession(model=model, system_prompt=system_prompt, messages=[])

    print("Persona CLI. Try: '/persona status', 'Talk to me as a broker', '/persona policyholder'")

    # Continuous loop for user input
    while True:
        try:
            user = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break

        if not user:
            continue  # skip empty input

        if user.lower() in {"/exit", "/quit"}:
            print("Goodbye.")
            break

        # Pass input through the PersonaSession handler
        reply = session.handle(user)
        print(f"Bot: {reply}")

if __name__ == "__main__":
    main()
