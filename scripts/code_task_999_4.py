
# Load the API key from a local CSV file
import pandas as pd
df = pd.read_csv(r"---you csv file location with key---", header=None) # location should look this "C:\Users\userpc1\k1.csv"
k_value = df.iloc[0, 0]
print(">Key loaded.")

# Set up success and error loggers
import logging

# Logger for successful runs
success_logger = logging.getLogger("success_logger")
success_logger.setLevel(logging.INFO)
success_handler = logging.FileHandler("chat_success.log", encoding="utf-8")
success_handler.setFormatter(logging.Formatter("%(asctime)s - %(message)s"))
success_logger.addHandler(success_handler)

# Logger for failed runs
error_logger = logging.getLogger("error_logger")
error_logger.setLevel(logging.ERROR)
error_handler = logging.FileHandler("chat_errors.log", encoding="utf-8")
error_handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
error_logger.addHandler(error_handler)

# Load OpenAI API client
from openai import OpenAI, OpenAIError

# Function to send a chat message with various parameters
def send_chat_message(user_input: str, 
                      api_key_input: str, 
                      model_input: str = "gpt-4.1-nano", 
                      temperature_input: float = 0.7, 
                      max_tokens_input: int = 250, 
                      top_p_input: float = 0.5,
                      frequency_penalty_input: float = 1.0,
                      presence_penalty_input: float = 1.0) -> dict:

    client = OpenAI(api_key=api_key_input)

    try:
        response = client.chat.completions.create(
            model=model_input,
            messages=[{"role": "user", "content": user_input}],
            temperature=temperature_input,
            max_tokens=max_tokens_input,
            top_p=top_p_input,
            frequency_penalty=frequency_penalty_input,
            presence_penalty=presence_penalty_input
        )

        reply = response.choices[0].message.content.strip()

        # Log the successful interaction
        success_logger.info(
            f"Prompt: {user_input} | Model: {model_input} | Temp: {temperature_input} | Tokens: {max_tokens_input} | "
            f"Top_p: {top_p_input} | Frequency penalty: {frequency_penalty_input} | Presence penalty: {presence_penalty_input} | Reply: {reply}"
        )

        return {"reply": reply, "error": None}

    except OpenAIError as e:
        # Log OpenAI API-specific errors
        error_logger.error(f"OpenAIError - Prompt: {user_input} | Error: {str(e)}")
        return {"reply": " Sorry, an OpenAI error occurred.", "error": str(e)}

    except Exception as e:
        # Log unexpected or system errors
        error_logger.exception(f"Unexpected error during request: {user_input}")
        return {"reply": " An unexpected error occurred.", "error": str(e)}

# Wrapper to catch and log TypeErrors from incorrect usage
from datetime import datetime

def run_chat(*args, **kwargs) -> dict:
    try:
        return send_chat_message(*args, **kwargs)
    except TypeError as e:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S,%f")[:-3]
        with open("chat_errors.log", "a", encoding="utf-8") as f:
            f.write(f"{timestamp} - ERROR - Function call failed: {str(e)}\n")
        return {"reply": " Function was called incorrectly.", "error": str(e)}

# Run sample test cases
# Test 1: Valid request
result = run_chat("What is the capital of the Argentina?", api_key_input=k_value)
print("Reply:", result["reply"])
print("Error Info:", result["error"])

# Test 2: Invalid API key
fake_key = "sk-invalid-123"
result = run_chat("What is the capital of the Belgium?", api_key_input=fake_key)
print("Reply:", result["reply"])
print("Error Info:", result["error"])

# Test 3: Invalid model
result = run_chat("What is the capital of the China?", api_key_input=k_value, model_input="fake-model-xyz")
print("Reply:", result["reply"])
print("Error Info:", result["error"])

# Test 4: Invalid temperature
result = run_chat("What is the capital of the Denmark?", api_key_input=k_value, temperature_input=100)
print("Reply:", result["reply"])
print("Error Info:", result["error"])

# Test 5: Missing parameters
result = run_chat()
print("Reply:", result["reply"])
print("Error Info:", result["error"])
