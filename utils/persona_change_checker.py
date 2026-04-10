from __future__ import annotations
from typing import Union, Tuple, Optional
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage
from openai import OpenAI

from utils.prompt_utils import Persona, Tone, Domain, generate_system_prompt
from utils.logging_setup import get_loggers
from config.config import LoggerConfig

logger_info, logger_error = get_loggers(LoggerConfig())

_PERSONA_LABELS = {
    "POLICYHOLDER": Persona.POLICYHOLDER,
    "PROSPECT": Persona.PROSPECT,
    "BROKER": Persona.BROKER,
}


def check_persona_change(
    model: Union[BaseChatModel, OpenAI],
    user_text: str,
    messages: Optional[list[BaseMessage]] = None,
    answer_function=None,
) -> str:
    """
    LLM-based detector to see if the user explicitly wants to change the chatbot persona.
    Returns one of:
      - "NO"                         -> no change requested
      - "YES: POLICYHOLDER"         -> switch to that persona
      - "YES: PROSPECT"
      - "YES: BROKER"
    """
        if messages is None:
                messages = []

    try:
        system_prompt = generate_system_prompt(
            persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
            tone=Tone.GENERAL_TONE_PROMPT,
            domain=Domain.INSURANCE_DOMAIN_PROMPT,
        )

        instruction = (
            "You are a classifier.\n"
            "Decide if the USER MESSAGE is asking to change the assistant's persona (i.e., how the AI should respond) "
            "to one of these options: POLICYHOLDER, PROSPECT, or BROKER.\n\n"
            "If yes, answer EXACTLY in the format: YES: <TARGET>\n"
            "Where <TARGET> is one of POLICYHOLDER, PROSPECT, BROKER.\n"
            "If not, answer EXACTLY: NO\n\n"
            "Do not include any explanations."
        )

        payload = f"{instruction}\n\nUSER MESSAGE:\n{user_text}"

        resp = answer_function(
            model=model,
            system_prompt=system_prompt,
            question=payload,
            messages=messages,
        )
        verdict = (resp or "").strip().upper()
        logger_info.info("persona_change verdict=%s", verdict[:160])
        return verdict
    except (AttributeError, TypeError, ValueError, RuntimeError) as e:
        logger_error.error("Error detecting persona change: %s", str(e), exc_info=True)
        return "NO"
