# chat_ai/chat_service.py
from dataclasses import dataclass
from datetime import datetime
from openai import OpenAIError

@dataclass
class ChatRequest:
    user_input: str
    model: str = "gpt-4.1-nano"
    temperature: float = 0.7
    max_tokens: int = 250
    top_p: float = 0.5
    frequency_penalty: float = 1.0
    presence_penalty: float = 1.0

def send_chat_message(client, request: ChatRequest, success_logger, error_logger) -> dict:
    """
    Send a chat completion request using a structured ChatRequest.
    Returns: {"reply": str | None, "error": str | None}
    """
    try:
        response = client.chat.completions.create(
            model = request.model,
            messages = [{"role": "user", "content": request.user_input}],
            temperature = request.temperature,
            max_tokens = request.max_tokens,
            top_p = request.top_p,
            frequency_penalty = request.frequency_penalty,
            presence_penalty = request.presence_penalty,
        )

        reply = response.choices[0].message.content.strip()
        success_logger.info(
            "Prompt: %s | Model: %s | Temp: %s | Tokens: %s | Top_p: %s | "
            "Frequency penalty: %s | Presence penalty: %s | Reply: %s",
            request.user_input, request.model, request.temperature, request.max_tokens,
            request.top_p, request.frequency_penalty, request.presence_penalty, reply
        )
        return {"reply": reply, "error": None}

    except OpenAIError as e:
        error_logger.error("OpenAIError - Prompt: %s | Error: %s", request.user_input, str(e))
        return {"reply": " Sorry, an OpenAI error occurred.", "error": str(e)}

    except Exception as e:
        error_logger.exception("Unexpected error during request: %s", request.user_input)
        return {"reply": " An unexpected error occurred.", "error": str(e)}

def run_chat(client, success_logger, error_logger, request: ChatRequest) -> dict:
    """
    Thin wrapper for parity with previous call sites.
    """
    return send_chat_message(client, request, success_logger, error_logger)
