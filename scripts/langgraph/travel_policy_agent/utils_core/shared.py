from __future__ import annotations

from typing import Any, Dict, List, Optional

from langchain_core.messages import AIMessage, HumanMessage


def is_unfilled(value) -> bool:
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
    return next((spec for spec in (field_specs or []) if spec.get("field") == field), None)


def is_applicable(data: dict, spec: dict | None) -> bool:
    if not spec:
        return True
    cond = spec.get("applies_when")
    if not cond:
        return True
    return all(data.get(k) == v for k, v in cond.items())


def get_last_message(state, role: str = "user", return_obj: bool = False):
    msgs = state.get("messages", [])
    for m in reversed(msgs):
        if role == "user" and isinstance(m, HumanMessage):
            return m if return_obj else getattr(m, "content", None)
        if role == "assistant" and isinstance(m, AIMessage):
            return m if return_obj else getattr(m, "content", None)
    return None


def find_next_field(state) -> str | None:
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
        except Exception:
            return ", ".join(str(x) for x in (value or []))

    if ftype == "list[string]" or (isinstance(value, list) and all(isinstance(x, str) for x in value)):
        return ", ".join(value)

    return str(value)
