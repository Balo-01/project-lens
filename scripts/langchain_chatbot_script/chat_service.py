import os
from dotenv import load_dotenv
from langchain_community.chat_message_histories import ChatMessageHistory

from scripts.langchain_chatbot_script.config import (ModelConfig,
                                                     PromptConfig,
                                                     LoggerConfig)
from scripts.langchain_chatbot_script.logging_setup import get_logger
from scripts.langchain_chatbot_script.openai_client import (build_prompt,
                                                            build_llm)


def create_chatbot(
    model: ModelConfig,
    prompt: PromptConfig,
    logger: LoggerConfig
):

    logger = get_logger(logger)

    try:
        load_dotenv()
        key = (os.getenv("OPENAI_API_KEY") or "").strip()
        if not key:
            raise EnvironmentError(
                "Please place the OpenAI key in your .env file.")

        if not (0.0 <= float(model.temperature) <= 2.0):
            raise ValueError(
                "Temperature must be between 0.0 and 2.0")
        if not (0.0 <= float(model.top_p) <= 1.0):
            raise ValueError(
                "Top_p must be in the interval [0.0, 1.0]")
        if not (-2.0 <= float(model.presence_penalty) <= 2.0):
            raise ValueError(
                "Presence_penalty must be between -2.0 and 2.0")
        if not (-2.0 <= float(model.frequency_penalty) <= 2.0):
            raise ValueError(
                "Frequency_penalty must be between -2.0 and 2.0.")
        if not (isinstance(model.max_tokens, int) and model.max_tokens > 0):
            raise ValueError(
                "Max_tokens must be a positive integer.")

        prompt_template = build_prompt(prompt)
        llm = build_llm(model)
        pipeline = prompt_template | llm
        history = ChatMessageHistory()

        def chat_with_chatbot(user_input: str):
            try:
                if not user_input or not user_input.strip():
                    raise ValueError(
                        "Providing an empty input is not supported.")

                user_input = user_input.strip()

                trimmed = history.messages[
                          -(2 * prompt.memory_span):]

                output = pipeline.invoke({"user_input": user_input,
                                          "chat_history": trimmed})

                history.add_user_message(user_input)
                history.add_ai_message(output.content)

                return {
                    "reply": output.content.strip(),
                    "settings": model
                }
            except Exception as chatError:
                logger.error("Prompt: %s | Settings: %s | Error: %s: %s",
                             user_input,
                             model,
                             chatError.__class__.__name__,
                             str(chatError), exc_info=True)
                return {
                    "reply": "Something went wrong in the conversation.",
                    "settings": model,
                    "error": f"{chatError.__class__.__name__}: {chatError}"
                }

        return chat_with_chatbot

    except Exception as factoryError:
        logger.error(
            "Failed to create chatbot | Settings: %s | Error: %s: %s",
            model,
            factoryError.__class__.__name__,
            str(factoryError), exc_info=True
        )

        def dead_chatbot(_: str, err=factoryError):
            return {
                "reply": "Chatbot creation failed, retry.",
                "settings": model,
                "error": f"{err.__class__.__name__}: {err}",
            }

        return dead_chatbot
