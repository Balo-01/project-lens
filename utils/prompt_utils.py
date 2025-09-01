from enum import Enum


# Define enums for persona, tone, and domain instructions
class Persona(Enum):
    GENERAL_PERSONA_PROMPT = """
    """
    GENERAL_INSURANCE_PERSONA_PROMPT = """      
    """

class Tone(Enum):
    GENERAL_TONE_PROMPT = """
    """
    EMPTY_TONE_PROMPT = """
"""



class Domain(Enum):
    INSURANCE_DOMAIN_PROMPT = """
    You should respond only to insurance-related queries. 
    If the query is not related to insurance, politely inform the user that you can only assist with insurance-related questions.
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



