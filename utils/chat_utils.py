"""
Custom function to process user input and return response
This function can be modified to include any processing logic needed for the chatbot
"""

import time

def process_question(question: str) -> str:
    """Process the question and return it as is.

    Args:
        question (str): The question to process.    

    Returns:
        str: The processed question, which is the same as the input.
    """
    time.sleep(5)
    return question

