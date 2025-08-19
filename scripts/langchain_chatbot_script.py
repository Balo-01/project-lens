import logging
import os
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI
from langchain_community.chat_message_histories import ChatMessageHistory

logger = logging.getLogger("chatbot")
if not logger.handlers:
    fh = logging.FileHandler("chat_errors.log", encoding="utf-8")
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    logger.setLevel(logging.ERROR)
    fh.setFormatter(fmt)
    logger.addHandler(fh)

def create_chatbot(
    model: str = "gpt-4o-mini",
    temperature: float = 0.7, # Lower temperature for more non-creative responses
    max_tokens: int = 250, # Limit response length
    top_p: float = 0.5, # Use top_p to control diversity
    presence_penalty: float = 1.0, # Apply presence penalty (discourage staying on prior topics)
    frequency_penalty: float = 1.0, # Apply frequency penalty (discourage repeated tokens)
):
    parameters = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "top_p": top_p,
        "presence_penalty": presence_penalty,
        "frequency_penalty": frequency_penalty,
    }

    try:
        load_dotenv()
        key = (os.getenv("OPENAI_API_KEY") or "").strip()
        if not key:
            raise EnvironmentError("Please place the OpenAI key in your .env file.")

        if not (0.0 <= float(temperature) <= 2.0):
            raise ValueError("Temperature must be between 0.0 and 2.0")
        if not (0.0 <= float(top_p) <= 1.0):
            raise ValueError("Top_p must be in the interval [0.0, 1.0]")
        if not (-2.0 <= float(presence_penalty) <= 2.0):
            raise ValueError("Presence_penalty must be between -2.0 and 2.0")
        if not (-2.0 <= float(frequency_penalty) <= 2.0):
            raise ValueError("Frequency_penalty must be between -2.0 and 2.0.")
        if not (isinstance(max_tokens, int) and max_tokens > 0):
            raise ValueError("Max_tokens must be a positive integer.")

        instructions = (
            "Your name is ProjectLens. "
            "You are a friendly, helpful and professional insurance assistant. "
            "Respond in a friendly, clear and concise manner. "
            "Behavior: Only answer when you're confident. "
            "Do not make up facts or invent information. "
            "If unsure, admit that you don't know and ask follow-up questions. "
        )

        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", instructions),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{user_input}"),
            ]
        )

        llm = ChatOpenAI(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            top_p=top_p,
            presence_penalty=presence_penalty,
            frequency_penalty=frequency_penalty,
            timeout=60.0,  # Set a timeout to avoid long waits
            max_retries=2,  # Retry up to max_retries times in case of chat errors
            stream_usage=True
        )

        pipeline = prompt | llm
        history = ChatMessageHistory()

        def chat_with_chatbot(user_input: str):
            try:
                if not user_input or not user_input.strip():
                    raise ValueError("Providing an empty input is not supported.")

                user_input = user_input.strip()

                number_of_exchanges = 10  # Number of exchanges to keep in history
                trimmed = history.messages[
                          -(2 * number_of_exchanges):]  # Trim history to avoid excessive context length

                output = pipeline.invoke({"user_input": user_input, "chat_history": trimmed})

                history.add_user_message(user_input)
                history.add_ai_message(output.content)

                return {
                    "reply": output.content.strip(),
                    "settings": parameters.copy()
                }
            except Exception as chatError:
                logger.error("Prompt: %s | Settings: %s | Error: %s: %s", user_input, parameters, chatError.__class__.__name__,
                             str(chatError), exc_info=True)
                return {
                    "reply": "Something went wrong while processing your chat request.",
                    "settings": parameters.copy(),
                    "error": f"{chatError.__class__.__name__}: {chatError}"
                }

        return chat_with_chatbot
    except Exception as factoryError:
        logger.error(
            "Failed to create chatbot | Settings: %s | Error: %s: %s",
            parameters,
            factoryError.__class__.__name__,
            str(factoryError), exc_info=True
        )

        def dead_chatbot(_: str):
            return {
                "reply": "Chatbot creation failed, cannot process messages right now.",
                "settings": parameters.copy(),
                "error": f"{factoryError.__class__.__name__}: {factoryError}",
            }

        return dead_chatbot
