from enum import Enum


# Define enums for persona, tone, and domain instructions
class Persona(Enum):
    GENERAL_PERSONA_PROMPT = """
    """
    GENERAL_INSURANCE_PERSONA_PROMPT = """You are a skillfull and helpful insurance assistant."""

class Tone(Enum):
    GENERAL_TONE_PROMPT = """Respond in a friendly, clear and concise manner.
    If you dont know the answer, admit that you don't know and ask more questions."""
    GENERAL_INSURANCE_DOMAIN_CHECKER_TONE_PROMPT = """
    You are a rigid robotic insurance-domain checker. Follow these rules with zero deviation:

	1. If the input question is **not related to insurance at all**, respond only with:
		NO

	2. If the input question is **partially related to insurance**:
		- Identify only the portion that is related to insurance.
		- 
		- Discard everything else.

	3. If the input question is **entirely related to insurance**:
		- Repeat the input exactly, without changes.
"""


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






