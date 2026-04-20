from __future__ import annotations
from typing import Any
from langchain_core.messages import BaseMessage

from utils.prompt_utils import Persona, Tone, Domain, generate_system_prompt
from utils.logging_setup import get_loggers
from config.config import LoggerConfig


def _get_module_loggers():
    return get_loggers(LoggerConfig())

_PERSONA_TONE_RULES = {
    Persona.POLICYHOLDER: Tone.POLICYHOLDER_USER_TONE.value,
    Persona.PROSPECT:     Tone.PROSPECT_USER_TONE.value,
    Persona.BROKER:       Tone.BROKER_USER_TONE.value,
}

def check_answer_tone( 
    model: dict[str, Any] | None,
    persona: Persona,
    answer_text: str,
    messages: list[BaseMessage] | None = None,
    answer_function=None,
) -> str:
    """
    LLM-based tone check. Returns:
      - "YES" if answer respects tone rules aligned with current persona
      - "NO: <reasons>" if it doesn't respects and which rules are violated"""
    if messages is None:
                messages = []

    try:
        messages = messages or []

        system_prompt = generate_system_prompt(
            persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,  
            tone=Tone.GENERAL_INSURANCE_TONE_CHECKER_PROMPT,
            domain=Domain.GENERAL_INSURANCE_DOMAIN_CHECKER_PROMPT,
        )

        user_payload = (
            "You must check tone compliance for the following assistant reply.\n\n"
            f"Persona rules:\n{_PERSONA_TONE_RULES.get(persona, '')}\n\n"
            f"Assistant reply to check:\n{answer_text}\n"
            'Answer ONLY with "YES" if compliant, or "NO: <short reasons>" if not.'
        )

        resp = answer_function(
            model=model,
            system_prompt=system_prompt,
            question=user_payload,
            messages=messages,
        )

        verdict = (resp or "").strip()
        logger_info, logger_error = _get_module_loggers()
        logger_info.info(
            "tone_check verdict | persona=%s | verdict=%s",
            persona.value,
            verdict[:160]
        )
        return verdict

    except (AttributeError, TypeError, ValueError, RuntimeError) as e:
        logger_info, logger_error = _get_module_loggers()
        logger_error.error("Error checking tone: %s", str(e), exc_info=True)
        return "An error occurred while checking tone."
