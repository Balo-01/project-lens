GENERAL_PERSONA_INSTRUCTIONS = """

"""
GENERAL_TONE_INSTRUCTIONS = """

"""

GENERAL_DOMAIN_INSTRUCTIONS = """
You should respond only to insurance-related queries. 
If the query is not related to insurance, politely inform the user that you can only assist with insurance-related questions.
"""



# combined system prompt
def generate_system_prompt(persona: str = GENERAL_PERSONA_INSTRUCTIONS,
                           tone: str = GENERAL_TONE_INSTRUCTIONS,
                           domain: str = GENERAL_DOMAIN_INSTRUCTIONS
                           ) -> str:
    """
    Generate a combined system prompt from persona, tone, and domain instructions.
    
    Args:
        persona (str): Instructions defining the AI's persona.
        tone (str): Instructions defining the desired tone of responses.
        domain (str): Instructions defining the specific domain of knowledge.
    Returns:
        str: The combined system prompt.
        """
    return f"""

{GENERAL_PERSONA_INSTRUCTIONS}

{GENERAL_TONE_INSTRUCTIONS}

{GENERAL_DOMAIN_INSTRUCTIONS}
"""



