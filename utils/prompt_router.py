# 1. import stuff
from utils.prompt_utils import generate_system_prompt, Persona, Tone, Domain
from scripts.langchain_chatbot_script.openai_client import build_prompt, build_llm
from scripts.langchain_chatbot_script.config import PromptConfig, ModelConfig, LoggerConfig
from scripts.langchain_chatbot_script.logging_setup import get_logger
import logging  # Import logging to use predefined log level constants
import os

# Initialize the error logger using LoggerConfig
error_logger = get_logger(LoggerConfig(
    log_name="error_logger",
    log_file="chat_errors.log",
    log_level=logging.ERROR  # Use the integer value for the log level
))

# 2. create a function with question as argument. Inside the function create the domain_checker_prompt &
# using question as a user message call an OPENAI instance with a very low temperature and return the response string.
def check_question_domain(question: str) -> str:
    """
    Check if the given question is related to the insurance domain.

    Args:
        question (str): The user's question.

    Returns:
        str: The response from the OpenAI instance indicating if the question is related to insurance.
    """
    # Generate the system prompt using the special function from prompt_utils
    system_prompt = generate_system_prompt(
        persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
        tone=Tone.GENERAL_INSURANCE_DOMAIN_CHECKER_TONE_PROMPT,
        domain=Domain.GENERAL_INSURANCE_DOMAIN_CHECKER_PROMPT
    )

    # Create the PromptConfig with the system prompt
    prompt_config = PromptConfig(
        instructions=system_prompt,  # Place the system prompt here
        chat_history=[],  # No chat history for this request
        user_input=question  # User's question
    )

    # Build the prompt using the `build_prompt` function
    prompt_template = build_prompt(prompt_config)

    # Create the ModelConfig for the LLM
    model_config = ModelConfig(
        model="gpt-4o-mini",  # Replace with the correct model name
        temperature=0,  # Low temperature for deterministic responses
        max_tokens=150,  # Adjusted to allow meaningful responses
        top_p=1.0,
        presence_penalty=0.0,
        frequency_penalty=0.0,
        api_key=os.getenv("OPENAI_API_KEY")  # Ensure your API key is set in the environment
    )

    # Build the LLM using the `build_llm` function
    llm = build_llm(model_config)

    try:
        # Call the LLM with the prompt
        response = llm(prompt_template.format_prompt(chat_history=[], user_input=question).to_messages())

        # Extract and return the reply
        return response.content.strip()
    except Exception as e:
        # Handle any errors during the API call
        error_logger.error(f"Error during OpenAI call: {str(e)}")
        return f"An error occurred: {str(e)}"
    
if __name__ == "__main__":
    question = "Can you help me with my car insurance policy?"
    print(f'{question}{check_question_domain(question)}')  # Expected: "YES" or the reformulated question.

    question = "What is the weather today?"
    print(f'{question}{check_question_domain(question)}')  # Expected: "NO"

    question = "Tell me more about your car insurance policy and give me the script to create a pandas dataframe in python."
    print(f'{question}{check_question_domain(question)}')  # Expected: "Tell me more about your insurance policy?"

    question = "My grandma told me stories about insurance when I was a kid, can you tell me more about insurance?"
    print(f'{question}{check_question_domain(question)}')  # Expected: "Tell me more about your insurance policy?"

