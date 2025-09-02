from openai import OpenAIError   # exception type from OpenAI client
# Function to actually send the chat request
def run_chat(client, logger, request, user_input) -> dict:
    """
    Send a chat completion request using data.
    Returns: {"reply": reply_text or None, "error": error_message or None}
    """
    try:
        logger.info("Sending request: %s", request)
        print("Request data:", request)
        # Call the OpenAI API with the request parameters
        response = client.responses.create(
            model = request.MODEL,
            input = [{"role": "user", "content": user_input}],
            temperature = request.TEMPERATURE,
            max_output_tokens = request.MAX_TOKENS,
            top_p = request.TOP_P,
            #frequency_penalty = request.frequency_penalty,
            #presence_penalty = request.presence_penalty,
        )

        # Extract the model's reply text
        reply = response.output_text

        # Log successful interaction
        logger.info(
            "Prompt: %s | Model: %s | Temp: %s | Tokens: %s | Top_p: %s | "
            "Frequency penalty: %s | Presence penalty: %s | Reply: %s",
            user_input, request.MODEL, request.TEMPERATURE, request.MAX_TOKENS,
            request.TOP_P, request.FREQUENCY_PENALTY, request.PRESENCE_PENALTY, reply
        )

        return {"reply": reply, "error": None}

    except OpenAIError as e:
        # API-specific error (like invalid key or wrong model)
        logger.error("OpenAIError - Prompt: %s | Error: %s", user_input, str(e))
        return {"reply": " Sorry, an OpenAI error occurred.", "error": str(e)}

    except Exception as e:
        # Catch any other errors (network, runtime, etc.)
        logger.exception("Unexpected error during request: %s", user_input)
        return {"reply": " An unexpected error occurred.", "error": str(e)}
