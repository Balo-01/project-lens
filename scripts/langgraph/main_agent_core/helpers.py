from __future__ import annotations

import json
import re
from typing import Any, Callable, Dict, List, Optional

from config.config import ModelConfig
from config.paths import POLICY_SOURCE_PDF
from utils.chat_utils import _attempt_input_redirect_langchain, _attempt_input_redirect_openai
from utils.policy_setup import policy_prompt_builder
from utils.prompt_utils import Domain, Persona, Tone, generate_system_prompt


def normalize_history(hist: Optional[List[Dict[str, Any]]]) -> List[Dict[str, str]]:
    if not hist:
        return []
    out: List[Dict[str, str]] = []
    for m in hist:
        role = str(m.get("role", "user"))
        content = str(m.get("content", ""))
        out.append({"role": role, "content": content})
    return out


def make_system_prompt() -> str:
    main_prompt = generate_system_prompt(
        persona=Persona.GENERAL_INSURANCE_PERSONA_PROMPT,
        tone=Tone.GENERAL_TONE_PROMPT,
        domain=Domain.INSURANCE_DOMAIN_PROMPT,
    )
    policy_prompt = policy_prompt_builder(
        pdf_paths=[POLICY_SOURCE_PDF],
        max_pages=None,
        size_cap_mb=80,
        clean=True,
        band_lines=3,
    )
    return main_prompt + "\n\n" + policy_prompt


def choose_input_redirect_fn() -> Callable[..., str]:
    return (
        _attempt_input_redirect_openai
        if ModelConfig.OPTION == "VANILLA"
        else _attempt_input_redirect_langchain
    )


def safe_json_from_text(text: str) -> Dict[str, Any]:
    text = text.strip()
    try:
        if text.startswith("{") and text.endswith("}"):
            return json.loads(text)
    except Exception:
        pass

    try:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            cand = text[start : end + 1]
            return json.loads(cand)
    except Exception:
        pass

    direction_match = re.search(r'"direction"\s*:\s*"([^"]+)"', text)
    answer_match = re.search(r'"answer"\s*:\s*"([^"]+)"', text)
    out: Dict[str, Any] = {}
    if answer_match:
        out["answer"] = answer_match.group(1)
    if direction_match:
        out["direction"] = direction_match.group(1)
    return out
