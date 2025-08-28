def apply_persona_tone(prompt: str, persona: str) -> str:
    """
    Modifies the prompt to enforce a specific persona tone.
    Args:
        prompt (str): The original prompt.
        persona (str): 'policyholder', 'prospect', or 'broker'.
    Returns:
        str: The prompt modified with the tone instruction.
    """
    if persona == "policyholder":
        tone_instruction = (
            "Reply in no more than 3 short sentences, use sequencing (e.g., 'Step 1'), avoid jargon."
        )
    elif persona == "prospect":
        tone_instruction = (
            "Reply in no more than 30 words, use bullets or emoji if possible."
        )
    elif persona == "broker":
        tone_instruction = (
            "Reply in at least 60 words, use formal phrasing, structured with bullets or paragraphs."
        )
    else:
        tone_instruction = " "
    return f"{tone_instruction}\n{prompt}"

