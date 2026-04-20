from __future__ import annotations

from typing import Any, Dict, List

from config.config import TravelAgentConfig
from utils.prompt_utils import Persona, Tone, generate_system_prompt

from scripts.langgraph.travel_policy_agent.utils_core.shared import find_spec, format_value_for_summary


def build_intent_detection_prompt(user_text: str) -> str:
    prompt = (
        "You are an intent classifier for a travel-insurance intake flow.\n"
        "Classify the latest user message into exactly one label:\n"
        "- 'escalate_human'  -> user asks for a human/operator/agent/support.\n"
        "- 'handoff_general' -> user stops/doesn't want to continue OR wants to switch topic/product.\n"
        "- 'continue'        -> otherwise.\n"
        "If uncertain, choose 'continue'.\n"
        "NOTE: Short replies like 'no', 'nu', 'nope', 'nah', 'not now', 'not yet', 'no thanks', 'no, I don't need it', 'no, I don't want it', or similar phrases NEVER mean handoff; classify them as 'continue'.\n"
        "Output strict JSON only.\n\n"
        f"User message: {user_text}\n\n"
        'Return: {"intent":"continue"|"handoff_general"|"escalate_human"}'
    )
    return prompt


def build_topic_classification_prompt(
    user_text: str,
    last_question: str = None,
    pending_field: str = None,
) -> str:
    prompt = (
        "Classify the topic for a travel-insurance intake.\n"
        "Labels: 'travel_policy' | 'policy_faq' | 'other_insurance' | 'non_insurance'.\n"
        "Rules:\n"
        "1) If the message is a direct answer to assistant's last question or provides a value for the pending field, label = \"travel_policy\" (NOT \"policy_faq\").\n"
        "2) \"policy_faq\" also applies to implicit questions or statements requesting clarification (no need for '?').\n"
        "3) If uncertain between \"travel_policy\" and \"policy_faq\": prefer \"travel_policy\" when the text looks like a value; otherwise \"policy_faq\".\n"
        "4) Short negatives like 'no', 'nu', 'nope' etc. -> \"travel_policy\".\n\n"
        " - Only return 'non_insurance' when the message is clearly unrelated to insurance/intake.\n"
        f"assistant_last_question: {last_question or '(none)'}\n"
        f"pending_field: {pending_field or '(unknown)'}\n"
        f"user_message: {user_text}\n\n"
        'Return JSON only: {"label":"travel_policy"|"policy_faq"|"other_insurance"|"non_insurance"}'
    )
    return prompt


def build_prompt_for_persona(persona_str: str) -> str:
    persona_str = persona_str.strip().lower()

    persona_map = {
        "policyholder": (Persona.POLICYHOLDER, Tone.POLICYHOLDER_USER_TONE),
        "prospect": (Persona.PROSPECT, Tone.PROSPECT_USER_TONE),
        "broker": (Persona.BROKER, Tone.BROKER_USER_TONE),
    }

    if persona_str not in persona_map:
        raise ValueError(f"Unknown persona '{persona_str}'. Expected one of {list(persona_map.keys())}")

    persona_enum, tone_enum = persona_map[persona_str]

    return generate_system_prompt(persona=persona_enum, tone=tone_enum)


def build_reply_prompt(persona: str, text: str) -> str:
    system_prompt = build_prompt_for_persona(persona)
    return f"{system_prompt}\n\nRephrase with tone and persona next text\n\n{text.strip()}"


def llm_classify_confirmation_prompt(user_text: str) -> str:
    prompt = (
        "You are a confirmation classifier.\n"
        f"User reply: {user_text}\n\n"
        "Decide the label:\n"
        "- 'affirmative' for clear confirmation (e.g., yes, ok, confirm, looks good)\n"
        "- 'negative' for rejection/changes (e.g., no, not correct, edit, change)\n"
        "- ambiguous: unclear, hedged, or indicating desire to change/edit/modify/fix/update. \n\n"
        "Tie-breaker: if both confirmation and change signals appear, choose ambiguous.\n"
        'Return JSON only with exactly one key:\n{"label": "affirmative" | "negative" | "ambiguous"}'
    )
    return prompt


def build_question_prompt(field: str, spec: dict | None, persona: str) -> str:
    system_prompt = build_prompt_for_persona(persona)
    ftype = (spec or {}).get("type", "string")
    question_seed = (spec or {}).get("question_seed", "string")

    return (
        f"{system_prompt}\n\n"
        "You are the Question Creator for a travel-insurance intake flow.\n"
        "- Produce ONE clear, friendly question to collect the missing field.\n"
        "- Do NOT include multiple questions in one message.\n"
        "- Keep it concise and unambiguous.\n\n"
        f"Field: {field}\n"
        f"Field: {ftype}\n"
        f"Question seed:\n{question_seed}\n\n"
        "Return JSON with exactly one key:\n"
        '{"question_text": "<the single question>"}\n'
    )


def build_extraction_prompt(
    field: str,
    ftype: str,
    user_text: str,
    options: List[str] = None,
) -> str:
    if ftype == "enum":
        return (
            f"You are an extraction function.\n"
            f"Field: {field}\n"
            f"Type: {ftype}\n"
            f"User reply: {user_text}\n\n"
            f"Options: {options}\n\n"
            "If the reply clearly matches one of the allowed options, return that exact string.\n"
            "If you cannot find a clear match, return null.\n\n"
            'Return JSON only, with this structure:\n{"value": "<one_of_options_or_null>"}'
        )

    if ftype == "date_iso":
        return (
            f"You are an extraction function.\n"
            f"Field: {field}\n"
            f"Type: {ftype}\n"
            f"User reply: {user_text}\n\n"
            "Extract the date in strict ISO format YYYY-MM-DD.\n"
            "If you cannot identify a valid date, return null.\n\n"
            'Return JSON only, with this structure:\n{"value": "YYYY-MM-DD" or null}'
        )

    if ftype == "list[int]":
        return (
            f"You are an extraction function.\n"
            f"Field: {field}\n"
            f"Type: {ftype}\n"
            f"User reply: {user_text}\n\n"
            "Extract all ages mentioned in the reply.\n"
            "Accept numbers written as digits or words (e.g., 34, 36, thirty-four, eighteen).\n"
            "Ignore unrelated numbers such as phone numbers, prices, dates, or IDs.\n"
            "If no valid ages are found, return null.\n\n"
            'Return JSON only, with this structure:\n{"value": [<int>, <int>, ...] or null}'
        )

    if ftype == "boolean":
        return (
            f"You are an extraction function.\n"
            f"Field: {field}\n"
            f"Type: {ftype}\n"
            f"User reply: {user_text}\n\n"
            "If the reply clearly expresses yes/positive, return true.\n"
            "If the reply clearly expresses no/negative, return false.\n"
            "If you cannot tell, return null.\n\n"
            'Return JSON only, with this structure:\n{"value": true | false | null}'
        )

    return (
        f"You are an extraction function.\n"
        f"Field: {field}\n"
        f"Type: {ftype}\n"
        f"User reply: {user_text}\n\n"
        "Extract a concise string representing the actual value.\n"
        "If you cannot find a meaningful value, return null.\n\n"
        'Return JSON only, with this structure:\n{"value": "<string>" or null}'
    )


def build_correction_extraction_prompt(
    *,
    user_text: str,
    data: Dict[str, Any],
    field_specs: List[Dict[str, Any]],
    ask_order: List[str],
) -> str:
    lines_allowed = []
    fields_in_order = ask_order[:] if ask_order else [s.get("field") for s in field_specs or [] if s.get("field")]
    seen = set()
    for f in fields_in_order:
        if not f or f in seen:
            continue
        seen.add(f)
        spec = find_spec(f, field_specs)
        ftype = spec.get("type", "string") if spec else "string"
        lines_allowed.append(f"- {f}: {ftype}")

    current_lines = []
    for f in fields_in_order:
        if f in seen:
            spec = find_spec(f, field_specs)
            current_lines.append(f"- {f}: {format_value_for_summary(data.get(f), spec)}")

    return (
        "You are a correction extractor.\n"
        "Task: From the user's free-text reply, detect which known fields should change and provide the new values.\n"
        "Return STRICT JSON with exactly one key 'items' (list).\n"
        "Each item must be: {\"field\": <one of the allowed keys>, \"new_value\": <value>}\n"
        "Typing rules by type:\n"
        "- date_iso -> 'YYYY-MM-DD'\n"
        "- boolean -> true/false\n"
        "- list[int] -> [int, int, ...]\n"
        "- enum -> exactly one of the allowed options\n"
        "- other types -> a concise string\n\n"
        "Allowed fields (keys):\n"
        + "\n".join(lines_allowed)
        + "\n\n"
        + "Current values:\n"
        + "\n".join(current_lines)
        + "\n\n"
        + "Business rules (guidance):\n"
        + TravelAgentConfig.CORRECTION_EXTRACTION_RULES
        + "\n\n"
        + f"User reply: {user_text}\n\n"
        + "Return JSON only:\n"
        + '{"items":[{"field":"<key>","new_value":<typed_value>"}]}'
    )


def build_faq_prompt(
    user_question: str,
    persona: str,
    last_llm_reply: str = None,
) -> str:
    system_prompt = build_prompt_for_persona(persona)
    return (
        f"{system_prompt}\n\n"
        "You are a Travel Policy helper.\n"
        "Use ONLY the POLICY_KB below to answer. If the answer is not in POLICY_KB, reply politely that you don't have this information\n"
        "Write in a natural, conversational tone (no bullet points, no lists).\n"
        f"'Always finish with a friendly follow-up question similar to {last_llm_reply}, but rephrase it.'\n\n"
        f"POLICY_KB:\n{TravelAgentConfig.POLICY_KB_TEXT}\n\n"
        f"User question:\n{user_question}\n\n"
        f"Last LLM reply:\n{last_llm_reply}\n\n"
    )
