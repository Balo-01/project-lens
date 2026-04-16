import re
from typing import Any

MAX_LOG_STR_LEN = 1000
MAX_LOG_LIST_ITEMS = 20
MAX_LOG_DEPTH = 4

SENSITIVE_KEYS = {
    "api_key",
    "authorization",
    "token",
    "password",
    "secret",
    "email",
    "phone",
    "access_token",
    "refresh_token",
    "id_token",
    "api-key",
    "policy_id",
    "phone_number",
}


def _truncate_text(text: str, limit: int = MAX_LOG_STR_LEN) -> str:
    if len(text) <= limit:
        return text
    return f"{text[:limit]}...(truncated:{len(text)-limit} chars)"


def _mask_email(text: str) -> str:
    return re.sub(
        r"([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})",
        "[REDACTED_EMAIL]",
        text,
    )


def _mask_token_like(text: str) -> str:
    text = re.sub(r"(?i)bearer\s+[A-Za-z0-9._\-]+", "Bearer [REDACTED_TOKEN]", text)
    text = re.sub(r"sk-[A-Za-z0-9]{10,}", "sk-[REDACTED]", text)
    return text

def _mask_phone(text: str) -> str:
    return re.sub(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)", "[REDACTED_PHONE]", text)

def _mask_policy_id(text: str) -> str:
    # ex: TPL-20251120-6242
    return re.sub(r"\b[A-Z]{2,5}-\d{8}-\d{3,6}\b", "[REDACTED_POLICY_ID]", text)


def sanitize_log_value(value: Any, depth: int = 0) -> Any:
    if depth > MAX_LOG_DEPTH:
        return "[TRUNCATED_DEPTH]"

    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            key = str(k)
            out[key] = "[REDACTED]" if key.lower() in SENSITIVE_KEYS else sanitize_log_value(v, depth + 1)
        return out

    if isinstance(value, list):
        items = value[:MAX_LOG_LIST_ITEMS]
        out = [sanitize_log_value(v, depth + 1) for v in items]
        if len(value) > MAX_LOG_LIST_ITEMS:
            out.append(f"[TRUNCATED_LIST:{len(value)-MAX_LOG_LIST_ITEMS}]")
        return out

    if isinstance(value, tuple):
        return tuple(sanitize_log_value(v, depth + 1) for v in value[:MAX_LOG_LIST_ITEMS])

    if isinstance(value, bytes):
        return _truncate_text(value.decode("utf-8", errors="replace"))

    if isinstance(value, str):
        masked = _mask_token_like(value)
        masked = _mask_email(masked)
        masked = _mask_phone(masked)
        masked = _mask_policy_id(masked)
        return _truncate_text(masked)


    return value
