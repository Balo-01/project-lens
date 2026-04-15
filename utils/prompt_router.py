# 1. import stuff
from utils.prompt_utils import generate_system_prompt, Persona, Tone, Domain

# from utils.chat_utils import answer_question
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage
from openai import OpenAI
from typing import Optional, Union
from config.config import LoggerConfig
from utils.logging_setup import get_loggers

logger_info, logger_error = get_loggers(LoggerConfig())


# create a function with question as argument. Inside the function create the domain_checker_prompt &
# using question as a user message call an OPENAI instance with a very low temperature and return the response string.
def check_question_domain(
    model: Union[BaseChatModel, OpenAI],
    question: str,
    messages: Optional[list[BaseMessage]] = None,
    answer_function=None,
) -> str:
    """
    Check if the given question is related to the insurance domain.

    Args:
        model (Union[BaseChatModel, OpenAI]): The model instance.
        question (str): The user's question.
        messages (list[BaseMessage]): The chat history messages.
        answer_function (callable): The function to process the question.

    Returns:
        str: The response from the OpenAI instance indicating if the question is related to insurance.
    """
    # Generate the system prompt using the special function from prompt_utils
    if messages is None:
        messages = []

    try:
        system_prompt = generate_system_prompt(
            persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
            tone=Tone.GENERAL_INSURANCE_DOMAIN_CHECKER_TONE_PROMPT,
            domain=Domain.GENERAL_INSURANCE_DOMAIN_CHECKER_PROMPT,
        )

        response = answer_function(
            model=model,
            system_prompt=system_prompt,
            question=question,
            messages=messages,
        )
        logger_info.info("Made chabot call to check domain of the question.")
        return response
    except (AttributeError, TypeError, ValueError, RuntimeError) as e:
        logger_error.error("Error checking question domain: %s", str(e), exc_info=True)
        return "An error occurred while checking the question domain."


# # Test questions
#     question = "Can you help me with my car insurance policy?"
#     question = "What is the weather today?"
#     question = "Tell me more about your car insurance policy and give me the script to create a pandas dataframe in python."
#     question = "My grandma told me stories about insurance when I was a kid, can you tell me more about insurance?"
#     question = "I was in a car accident last week, what should I do about my insurance claim?"
#     question = "My house got flooded during the storm, how does homeowner's insurance work?"
#     question = "I'm 25 years old and healthy, do I really need life insurance?"
