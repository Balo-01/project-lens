GENERAL_PERSONA_INSTRUCTIONS = """

"""
GENERAL_TONE_INSTRUCTIONS = """

"""

GENERAL_DOMAIN_INSTRUCTIONS = """
You should respond only to insurance-related queries. 
If the query is not related to insurance, politely inform the user that you can only assist with insurance-related questions.
"""



# combined system prompt
GENERAL_SYSTEM_PROMPT = f"""

{GENERAL_PERSONA_INSTRUCTIONS}

{GENERAL_TONE_INSTRUCTIONS}

{GENERAL_DOMAIN_INSTRUCTIONS}
"""



