import os
import time
import uuid
import json
import pathlib

from typing import  Optional, Dict, Any, List

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import stringWidth

from config.config import TravelAgentConfig
from utils.logging_setup import get_loggers
from utils.prompt_utils import generate_system_prompt, Persona, Tone
from config.config import LoggerConfig

info_logger, error_logger = get_loggers(LoggerConfig())

def is_unfilled(value) -> bool:
    """
    Checks if a value is considered unfilled (empty, None, or blank).

    """    
    if value is None:
        return True
    if isinstance(value, bool):
        return False
    if isinstance(value, str):
        return len(value.strip()) == 0
    if isinstance(value, (list, tuple, set, dict)):
        return len(value) == 0
    return False

def find_spec(field: str, field_specs: list[dict]) -> dict | None:
    """
    Finds the specification dictionary for a given field name.
    """
    return next((spec for spec in (field_specs or []) if spec.get("field") == field), None)

def is_applicable(data: dict, spec: dict | None) -> bool:
    """
    Determines if a field specification applies to the current data.
    """
    if not spec:
        return True
    cond = spec.get("applies_when")
    if not cond:
        return True
    return all(data.get(k) == v for k, v in cond.items())

def get_last_message(state, role: str = "user", return_obj: bool = False) -> str | BaseMessage | None:
    """
    Retrieves the last message from the conversation history for a given role.
    """
    msgs = state.get("messages", [])
    for m in reversed(msgs):
        if role == "user" and isinstance(m, HumanMessage):
            return m if return_obj else (getattr(m, "content", None))
        if role == "assistant" and isinstance(m, AIMessage):
            return m if return_obj else (getattr(m, "content", None))
    return None

def find_next_field(state) -> str | None: 
    """
    Finds the next unanswered and applicable field in the intake order.
    """
    data = state.get("data", {}) or {} 
    specs = state.get("field_specs", []) or [] 
    order = state.get("ask_order", []) or [] 
    for field in order: 
        spec = find_spec(field, specs) 
        if not is_applicable(data, spec):
             continue 
        if is_unfilled(data.get(field)): 
            return field 
    return None 

def select_fields_for_summary(
    data: Dict[str, Any],
    ask_order: List[str],
    field_specs: List[Dict[str, Any]],
) -> List[str]:
    """
    Selects fields with filled values to be included in the summary display.
    """
    selected: List[str] = []
    data = data or {}
    for field in ask_order or []:
        spec = find_spec(field, field_specs or [])
        if not is_applicable(data, spec):
            continue
        if is_unfilled(data.get(field)):
            continue
        selected.append(field)
    return selected

def update_data(data: dict, updates: dict | list[dict]) -> dict:
    """
    Updates the intake data dictionary with new values from updates.
    """
    new_data = dict(data or {})
    if isinstance(updates, list):
        for item in updates:
            f = item.get("field")
            v = item.get("new_value")
            if f is not None:
                new_data[f] = v
    elif isinstance(updates, dict):
        f = updates.get("field")
        v = updates.get("value")
        if f is not None:
            new_data[f] = v
    return new_data

def format_value_for_summary(field: str, value: Any, spec: Optional[dict] = None) -> str:
    """    
    Formats a field value for display in a summary, based on type and spec.
    """
    if value is None:
        return ""

    if field == "contact_name" and isinstance(value, str):
        return value.strip().title()
    if field == "contact_email" and isinstance(value, str):
        return value.strip().lower()

    ftype = (spec or {}).get("type", "string")

    if ftype == "boolean" or isinstance(value, bool):
        return "Yes" if bool(value) else "No"

    if ftype == "date_iso":
        return str(value)

    if ftype == "list[int]":
        try:
            ints = [int(v) for v in (value or [])]
            return ", ".join(str(x) for x in ints)
        except (TypeError, ValueError):
            return ", ".join(str(x) for x in (value or []))

    if ftype == "list[string]" or (isinstance(value, list) and all(isinstance(x, str) for x in value)):
        return ", ".join(value)

    return str(value)

def build_intent_detection_prompt(user_text: str) -> str:
    """
    Builds a prompt for intent classification of the user's message in the travel-insurance intake flow.
    """
    prompt = (
        "You are an intent classifier for a travel-insurance intake flow.\n"
        "Classify the latest user message into exactly one label:\n"
        "- 'escalate_human'  → user asks for a human/operator/agent/support.\n"
        "- 'handoff_general' → user stops/doesn't want to continue OR wants to switch topic/product.\n"
        "- 'continue'        → otherwise.\n"
        "If uncertain, choose 'continue'.\n"
        "NOTE: Short replies like 'no', 'nu', 'nope', 'nah', 'not now', 'not yet', 'no thanks', 'no, I don’t need it', 'no, I don’t want it', or similar phrases NEVER mean handoff; classify them as 'continue'.\n"
        "Output strict JSON only.\n\n"
        f"User message: {user_text}\n\n"
        'Return: {"intent":"continue"|"handoff_general"|"escalate_human"}'
    )
    return prompt
    
def build_topic_classification_prompt(
    user_text: str,
    last_question: str = None,
    pending_field: str = None
) -> str:
    """
    Builds a prompt for topic classification of the user's message in the travel-insurance intake flow.
    """
    prompt = (
        "Classify the topic for a travel-insurance intake.\n"
        "Labels: 'travel_policy' | 'policy_faq' | 'other_insurance' | 'non_insurance'.\n"
        "Rules:\n"
        "1) If the message is a direct answer to assistant's last question or provides a value for the pending field, label = \"travel_policy\" (NOT \"policy_faq\").\n"
        "2) \"policy_faq\" also applies to implicit questions or statements requesting clarification (no need for '?').\n"
        "3) If uncertain between \"travel_policy\" and \"policy_faq\": prefer \"travel_policy\" when the text looks like a value; otherwise \"policy_faq\".\n"
        "4) Short negatives like 'no', 'nu', 'nope' etc. → \"travel_policy\".\n\n"
        " - Only return 'non_insurance' when the message is clearly unrelated to insurance/intake.\n"
        f"assistant_last_question: {last_question or '(none)'}\n"
        f"pending_field: {pending_field or '(unknown)'}\n"
        f"user_message: {user_text}\n\n"
        'Return JSON only: {"label":"travel_policy"|"policy_faq"|"other_insurance"|"non_insurance"}'
    )
    return prompt

def build_reply_prompt(
    persona: str,
    text: str,
) -> str:
    """
    Builds a reply prompt for the agent, rephrasing text with the specified persona and tone.
    """
    system_prompt = build_prompt_for_persona(persona)
    prompt = f"{system_prompt}\n\nRephrase with tone and persona next text\n\n{text.strip()}"
    
    return prompt

def build_prompt_for_persona(persona_str: str) -> str:
    """
    Builds a system prompt for the specified persona and tone.
    """
    persona_str = persona_str.strip().lower()

    persona_map = {
        "policyholder": (Persona.POLICYHOLDER, Tone.POLICYHOLDER_USER_TONE),
        "prospect": (Persona.PROSPECT, Tone.PROSPECT_USER_TONE),
        "broker": (Persona.BROKER, Tone.BROKER_USER_TONE),
    }

    if persona_str not in persona_map:
        raise ValueError(f"Unknown persona '{persona_str}'. Expected one of {list(persona_map.keys())}")

    persona_enum, tone_enum = persona_map[persona_str]

    return generate_system_prompt(
        persona=persona_enum,
        tone=tone_enum,
    )

def llm_classify_confirmation_prompt(user_text: str) -> str:
    """
    Builds a prompt for LLM to classify user confirmation (affirmative, negative, ambiguous).
    """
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

def build_question_prompt(
    field: str,
    spec: dict | None,
    persona: str
) -> str:
    """
    Builds a prompt for the agent to generate a question for a specific field.
    """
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
    """
    Builds a prompt for extracting a field value from the user's reply.
    """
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
    """
    Builds a prompt for extracting corrections from the user's reply in the intake flow.
    """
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
        "- date_iso → 'YYYY-MM-DD'\n"
        "- boolean → true/false\n"
        "- list[int] → [int, int, ...]\n"
        "- enum → exactly one of the allowed options\n"
        "- other types → a concise string\n\n"
        "Allowed fields (keys):\n" + "\n".join(lines_allowed) + "\n\n"
        "Current values:\n" + "\n".join(current_lines) + "\n\n"
        "Business rules (guidance):\n" + TravelAgentConfig.CORRECTION_EXTRACTION_RULES + "\n\n"
        f"User reply: {user_text}\n\n"
        "Return JSON only:\n"
        '{"items":[{"field":"<key>","new_value":<typed_value>"}]}'
    )

def build_faq_prompt(
    user_question: str,
    persona: str,
    last_llm_reply: str = None,
) -> str:
    system_prompt = build_prompt_for_persona(persona)
    """    
    Builds a prompt for answering FAQ questions using the policy knowledge base.
    """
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

def _wrap(text: str, max_w: float, size: int = 11) -> List[str]:
    """
    Wraps text into lines that fit within the specified width for PDF rendering.
    """
    words = str(text).split()
    if not words:
        return []
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if stringWidth(test, TravelAgentConfig.FONT, size) <= max_w:
            cur = test
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def _make_policy_id(prefix: str = "TPL") -> str:
    """
    Generates a unique policy ID with the given prefix.
    """
    ts = time.strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:4].upper()
    return f"{prefix}-{ts}-{suffix}"

def _generate_demo_policy_pdf(base_dir: str, data: Dict[str, Any], quote: Dict[str, Any]) -> str:
    """
    Generates a demo PDF for the policy using provided data and quote details.
    """
    os.makedirs(base_dir, exist_ok=True)
    inputs = quote.get("inputs", {}) or {}
    policy_id = inputs.get("policy_id") or f"TPL-{time.strftime('%Y%m%d')}-{os.urandom(2).hex().upper()}"

    c = canvas.Canvas(os.path.join(base_dir, f"{policy_id}.pdf"), pagesize=A4)
    width, height = A4
    x0, y = TravelAgentConfig.MARGIN, height - TravelAgentConfig.MARGIN
    
    def _yes_no(v) -> str:
        return "Yes" if bool(v) else "No"

    def gap(px=TravelAgentConfig.SECTION_GAP) -> None:
        nonlocal y
        y -= px

    def _fmt_money(x, currency="") -> str:
        try:
            return f"{currency}{float(x):.2f}"
        except (TypeError, ValueError):
            return str(x)
    
    def header() -> None:
        nonlocal y
        c.setFont("Helvetica-Bold", 20)
        c.drawString(x0, y, f"Policy {policy_id}")
        y -= 4
        c.setFont("Helvetica", 9); c.setFillColor(colors.grey)
        c.drawRightString(width - TravelAgentConfig.MARGIN, y, time.strftime("Generated on %Y-%m-%d %H:%M"))
        c.setFillColor(colors.black)
        y -= TravelAgentConfig.HEADER_GAP


    def section(title: str, first=False) -> None:
        nonlocal y
        if not first: gap()
        c.setFont("Helvetica-Bold", 13); c.drawString(x0, y, title); y -= 6
        c.setStrokeColor(colors.lightgrey); c.line(x0, y, width - TravelAgentConfig.MARGIN, y); y -= 12

    def kv(label: str, value) -> None:
        nonlocal y
        label_txt = f"{label}: "
        lab_font, lab_size = "Helvetica-Bold", 11
        val_font, val_size = "Helvetica", 11
        lab_w = stringWidth(label_txt, lab_font, lab_size)
        max_val_w = (width - TravelAgentConfig.MARGIN) - (x0 + lab_w)

        c.setFont(lab_font, lab_size); c.drawString(x0, y, label_txt)
        c.setFont(val_font, val_size)
        v = ", ".join(map(str, value)) if isinstance(value, (list, tuple)) else (value if value not in (None, "") else "-")
        lines = _wrap(str(v), max_val_w, val_size) or ["-"]
        c.drawString(x0 + lab_w, y, lines[0]); y -= TravelAgentConfig.LINE_H
        for extra in lines[1:]:
            c.drawString(x0 + lab_w, y, extra); y -= TravelAgentConfig.LINE_H

    def paragraph(text: str) -> None:
        nonlocal y
        c.setFont("Helvetica", 11)
        for ln in _wrap(text, width - 2*TravelAgentConfig.MARGIN):
            c.drawString(x0, y, ln); y -= TravelAgentConfig.LINE_H

    def footer_once() -> None:
        c.setFont("Helvetica", 9); c.setFillColor(colors.grey)
        c.drawRightString(width - TravelAgentConfig.MARGIN, TravelAgentConfig.FOOTER_Y, f"Page {c.getPageNumber()}")
        c.setFillColor(colors.black)

    header()

    section("Collected Data", first=True)
    trip_type = inputs.get("trip_type") or data.get("trip_type")
    region    = inputs.get("region") or data.get("destination_region")
    kv("Trip type", trip_type or "-")
    kv("Region", region or "-")
    if trip_type == "Single":
        kv("Start date", data.get("start_date") or "-")
        kv("End date", data.get("end_date") or "-")
    else:
        kv("Max days per trip", data.get("max_days_per_trip") or "-")
    kv("Traveller ages", data.get("traveller_ages") or "-")
    kv("Add-on: Extreme sports", _yes_no(inputs.get("add_on_extreme_sports")))
    kv("Add-on: Cancellation",  _yes_no(inputs.get("add_on_cancellation")))
    kv("Add-on: Baggage",       _yes_no(inputs.get("add_on_baggage")))
    kv("Contact name",  data.get("contact_name") or "-")
    kv("Contact email", data.get("contact_email") or "-")
    kv("Contact phone", data.get("contact_phone") or "-")
    if data.get("broker_name"):
        kv("Broker name", data.get("broker_name"))
    if data.get("broker_email"):
        kv("Broker email", data.get("broker_email"))
    section("Price Details")
    if trip_type == "Single":
        if inputs.get("days") is not None:            kv("Days", inputs["days"])
        if inputs.get("age_factor_avg") is not None:  kv("Age avg factor", inputs["age_factor_avg"])
    else:  
        if inputs.get("annual_base") is not None:     kv("Annual base", inputs["annual_base"])
        if inputs.get("max_days_factor") is not None: kv("Max days factor", inputs["max_days_factor"])
        if inputs.get("age_factor_top") is not None:  kv("Age top factor", inputs["age_factor_top"])

    section("Totals")
    kv("Add-ons total", _fmt_money(quote.get("addons", 0.0), currency=TravelAgentConfig.CURRENCY))
    kv("Base", _fmt_money(quote.get("base", 0.0), currency=TravelAgentConfig.CURRENCY))
    kv("Final premium", _fmt_money(quote.get("final", 0.0), currency=TravelAgentConfig.CURRENCY))

    section("Disclaimer")
    paragraph(TravelAgentConfig.DISCLAIMER)

    footer_once()
    c.save()
    return os.path.abspath(c._filename)

def save_policy_snapshot(state: dict) -> str:
    """
    Saves a snapshot of the policy data and quote to a JSON file.
    """
    pathlib.Path(TravelAgentConfig.OUT_DIR).mkdir(exist_ok=True)
    
    data = state.get("data") or {}
    quote = state.get("quote") or {}
    policy_id = quote.get("policy_id") or str(uuid.uuid4())

    snapshot = {
        "policy_id": policy_id,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "data": data,
        "quote": quote,
    }

    json_path = f"{TravelAgentConfig.OUT_DIR}/{policy_id}_snapshot.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)

    return json_path