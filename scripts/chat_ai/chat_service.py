from dataclasses import dataclass
from openai import OpenAIError   # exception type from OpenAI client

# Define a structured "request" for the API using a dataclass
@dataclass
class ChatRequest:
    user_input: str                 # the prompt text from the user
    model: str = "gpt-4.1-nano"     # which OpenAI model to use
    temperature: float = 0.7        # creativity of output (0 = deterministic, higher = more random)
    max_tokens: int = 250           # maximum length of response
    top_p: float = 0.5              # nucleus sampling (probability cutoff)
    frequency_penalty: float = 1.0  # discourage repeating words
    presence_penalty: float = 1.0   # encourage introducing new topics

# Function to actually send the chat request
def send_chat_message(client, request: ChatRequest, success_logger, error_logger) -> dict:
    """
    Send a chat completion request using ChatRequest data.
    Returns: {"reply": reply_text or None, "error": error_message or None}
    """
    try:
        # Call the OpenAI API with the request parameters
        response = client.chat.completions.create(
            model=request.model,
            messages=[{"role": "user", "content": request.user_input}],
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            top_p=request.top_p,
            frequency_penalty=request.frequency_penalty,
            presence_penalty=request.presence_penalty,
        )

        # Extract the model's reply text
        reply = response.choices[0].message.content.strip()

        # Log successful interaction
        success_logger.info(
            "Prompt: %s | Model: %s | Temp: %s | Tokens: %s | Top_p: %s | "
            "Frequency penalty: %s | Presence penalty: %s | Reply: %s",
            request.user_input, request.model, request.temperature, request.max_tokens,
            request.top_p, request.frequency_penalty, request.presence_penalty, reply
        )

        return {"reply": reply, "error": None}

    except OpenAIError as e:
        # API-specific error (like invalid key or wrong model)
        error_logger.error("OpenAIError - Prompt: %s | Error: %s", request.user_input, str(e))
        return {"reply": " Sorry, an OpenAI error occurred.", "error": str(e)}

    except Exception as e:
        # Catch any other errors (network, runtime, etc.)
        error_logger.exception("Unexpected error during request: %s", request.user_input)
        return {"reply": " An unexpected error occurred.", "error": str(e)}

# Small wrapper so other code can call `run_chat` instead of `send_chat_message`
def run_chat(client, success_logger, error_logger, request: ChatRequest) -> dict:
    return send_chat_message(client, request, success_logger, error_logger)
