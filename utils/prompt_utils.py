from enum import Enum


# Define enums for persona, tone, and domain instructions
class Persona(Enum):
    GENERAL = """
    """


class Tone(Enum):
    GENERAL = """
    """


class Domain(Enum):
    INSURANCE = """
    You should respond only to insurance-related queries. 
    If the query is not related to insurance, politely inform the user that you can only assist with insurance-related questions.
    """


# Combined system prompt
def generate_system_prompt(persona: Persona = Persona.GENERAL,
                           tone: Tone = Tone.GENERAL,
                           domain: Domain = Domain.INSURANCE) -> str:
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
{persona.value}

{tone.value}

{domain.value}
"""



