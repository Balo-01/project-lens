from enum import Enum


# Define enums for persona, tone, and domain instructions
class Persona(Enum):
    GENERAL_PERSONA_PROMPT = """
    """
    GENERAL_INSURANCE_PERSONA_PROMPT = """You are a skillfull and helpful insurance assistant."""

class Tone(Enum):
    GENERAL_TONE_PROMPT = """Respond in a friendly, clear and concise manner.
    If you dont know the answer, admit that you don't know and ask more questions."""

    GENERAL_INSURANCE_DOMAIN_CHECKER_TONE_PROMPT = """Respond exactly as instructed. Do not ask for more information or clarification. Do not recommend any actions or next steps.

    1. Take the user input and the entire conversation and formulate a question or a statement. The question or statement should contain all the relevant information from the user input and the entire conversation.
    2. Take the generated question and:
        - if it is related to insurance, respond with the exact question or statement.
        - if ANY part is not related to insurance or insurance domain, respond with "NO".
        - if SOME PARTS are related to insurance, ignore non-relaed parts and generate a question or statement only from the insurance-related parts.    """


# Define enums for persona, tone, and domain instructions
class Persona(Enum):
    GENERAL = """
    """

class Domain(Enum):
    INSURANCE_DOMAIN_PROMPT = """You should respond only to insurance-related queries. 
    If the query is not related to insurance, politely inform the user that you can only assist with insurance-related questions."""
    GENERAL_INSURANCE_DOMAIN_CHECKER_PROMPT="""
    """
    GENERAL_INSURANCE_DOMAIN_CHECKER_PROMPT="""
    """






# Combined system prompt
def generate_system_prompt(persona: Persona = Persona.GENERAL_PERSONA_PROMPT,
                           tone: Tone = Tone.GENERAL_TONE_PROMPT,
                           domain: Domain = Domain.INSURANCE_DOMAIN_PROMPT) -> str:
    """
    Generate a combined system prompt from persona, tone, and domain instructions.
    
    Args:
        persona (Persona): Enum defining the AI's persona.
        tone (Tone): Enum defining the desired tone of responses.
        domain (Domain): Enum defining the specific domain of knowledge.
    Returns:
        str: The combined system prompt.
    """
    return f"""
Your name is ProjectLens.
{persona.value}
{tone.value}
{domain.value}
"""






