import re
from typing import Any

MAX_LOG_STR_LEN = 20000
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

def _mask_password_like(text: str) -> str:
    return re.sub(
        r"(?i)(\bpassword\b\s*(?:is|=|:)\s*)(\"[^\"]*\"|'[^']*'|[^\s,;]+)",
        r"\1[REDACTED_PASSWORD]",
        text,
    )

def _mask_policy_id(text: str) -> str:
    pattern = r"\b(?P<prefix>[A-Z]{2,5})-(?P<middle>\d{8})-(?P<suffix>[A-Z0-9]{3,10})\b"

    def _repl(match: re.Match) -> str:
        prefix = match.group("prefix")
        suffix = match.group("suffix")
        visible_suffix = suffix[-4:] if len(suffix) > 4 else suffix
        return f"{prefix}-[REDACTED]-{visible_suffix}"

    return re.sub(pattern, _repl, text)

def _mask_policy_id_value(value: Any) -> str:
    if not isinstance(value, str):
        return "[REDACTED_POLICY_ID]"

    raw = value.strip()
    if not raw:
        return "[REDACTED_POLICY_ID]"

    masked = _mask_policy_id(raw)
    if masked != raw:
        return masked

    return f"[REDACTED]-{raw[-4:]}" if len(raw) >= 4 else "[REDACTED_POLICY_ID]"


def sanitize_log_value(value: Any, depth: int = 0) -> Any:
    if depth > MAX_LOG_DEPTH:
        return "[TRUNCATED_DEPTH]"

    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            key = str(k)
            lowered_key = key.lower()

            if lowered_key == "policy_id":
                out[key] = _mask_policy_id_value(v)
            elif lowered_key in SENSITIVE_KEYS:
                out[key] = "[REDACTED]"
            else:
                out[key] = sanitize_log_value(v, depth + 1)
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
        masked = _mask_password_like(masked)
        masked = _mask_policy_id(masked)
        masked = _mask_phone(masked)
        return _truncate_text(masked)


    return value
