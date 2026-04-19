import re
from typing import Any

MAX_LOG_STR_LEN = 20000
MAX_LOG_LIST_ITEMS = 20
MAX_LOG_DEPTH = 4

# Keys are matched in normalized form: lowercase + remove spaces/_/-
POLICY_ID_KEYS = {
    "policyid",
    "policynumber",
    "policyno",
    "policynum",
    "numarpolita",
    "idpolita",
}
NAME_KEYS = {"name", "fullname", "contactname", "firstname", "lastname"}
EMAIL_KEYS = {"email"}
PHONE_KEYS = {"phone", "phonenumber"}
PASSWORD_KEYS = {"password", "passwd", "pwd", "parola"}
TOKEN_KEYS = {"authorization", "token", "accesstoken", "refreshtoken", "idtoken", "apikey"}
SECRET_KEYS = {"secret"}

SENSITIVE_KEYS = (
    POLICY_ID_KEYS
    | NAME_KEYS
    | EMAIL_KEYS
    | PHONE_KEYS
    | PASSWORD_KEYS
    | TOKEN_KEYS
    | SECRET_KEYS
)

EMAIL_RE = re.compile(r"([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
PHONE_CANDIDATE_RE = re.compile(
    r"(?<![\w-])(?:\+?\d|(?:\(\d{2,4}\)\s*))[\d\s().-]{6,}\d(?![\w-])"
)
DATE_LIKE_RE = re.compile(r"^\d{4}[-/.]\d{2}[-/.]\d{2}(?:[-/.]\d{1,4})?$")

BEARER_RE = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]+\b")
OPENAI_KEY_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{10,}\b")

# Strict format: ABC-20240101-XYZ123
POLICY_ID_RE = re.compile(
    r"\b(?P<prefix>[A-Za-z]{2,5})-(?P<middle>\d{8})-(?P<suffix>[A-Za-z0-9]{3,10})\b",
    re.IGNORECASE,
)

# Generic format: ID-12345-67890 / POL-123-456
GENERIC_ID_NUM_NUM_RE = re.compile(
    r"\b(?P<prefix>ID|POL|CLM|TPL|TRVL|HOME)-(?P<part1>\d{2,12})-(?P<part2>\d{2,12})\b",
    re.IGNORECASE,
)

JSON_PASSWORD_RE = re.compile(
    r"(?i)(?P<prefix>\"?(?:password|passwd|pwd|parola)\"?\s*:\s*)"
    r"(?P<secret>\"[^\"]*\"|'[^']*'|[^,\s}]+)"
)

PASSWORD_CONTEXT_RE = re.compile(
    r"(?i)\b(?P<label>password|passwd|pwd|parola)\b"
    r"(?:\s+(?:is|este|e|isd)|\s*[:=]|\s*->|\s*=>)\s*"
    r"(?P<secret>\"[^\"]+\"|'[^']+'|[^\s,;]+)"
)

POLICY_ID_CONTEXT_RE = re.compile(
    r"(?i)\b(?P<label>"
    r"policy[\s_-]*id|policy[\s_-]*number|policy[\s_-]*no|policy[\s_-]*num|"
    r"id-ul\s+politei|numarul\s+politei|id[\s_-]*polita"
    r")\b\s*(?:is|=|:|->|=>|este|e|id)?\s*"
    r"(?P<value>[A-Za-z0-9]{2,12}-[A-Za-z0-9]{2,12}-[A-Za-z0-9]{2,12})"
)

NAME_CONTEXT_RE = re.compile(
    r"(?im)\b("
    r"my name is|i am|i'm|ma numesc|mă numesc|numele meu este|"
    r"contact[\s_-]*name|customer[\s_-]*name|full[\s_-]*name"
    r")\b[ \t]*(?:is|=|:|->|=>)?[ \t]+"
    r"([A-Za-zĂÂÎȘȚăâîșț][A-Za-zĂÂÎȘȚăâîșț'\-]{1,30}"
    r"(?:[ \t]+[A-Za-zĂÂÎȘȚăâîșț][A-Za-zĂÂÎȘȚăâîșț'\-]{1,30}){0,2})"
)

TOKEN_CONTEXT_RE = re.compile(
    r"(?i)\b(?P<label>"
    r"authorization|token|access[\s_-]*token|refresh[\s_-]*token|id[\s_-]*token|api[\s_-]*key"
    r")\b(?P<gap>\s*)(?P<sep>:|=|->|=>|\bis\b)(?P<post>\s*)"
    r"(?P<secret>Bearer\s+[A-Za-z0-9._\-]+|\"[^\"]+\"|'[^']+'|[^\s,;]+)"
)

KV_CONTEXT_RE = re.compile(
    r"""(?im)
    (?<![\w])
    (?P<q>["']?)
    (?P<label>
      name|full[_-]?name|contact[_-]?name|first[_-]?name|last[_-]?name|
      email|phone(?:[_-]?number)?|
      authorization|token|access[_-]?token|refresh[_-]?token|id[_-]?token|api[_-]?key|secret|
      password|passwd|pwd|parola|
      policy[_-]?id|policy[_-]?number|policy[_-]?no|policy[_-]?num|numar[_-]?polita|id[_-]?polita
    )
    (?P=q)
    (?P<gap>\s*)
    (?P<sep>:|=|->|=>|\bis\b)
    (?P<post>\s*)
    (?P<value>"[^"\n]*"|'[^'\n]*'|[^\n,;]+)
    """,
    re.VERBOSE,
)

# Bare-name line (e.g., "ion pop")
BARE_NAME_LINE_RE = re.compile(
    r"(?im)^(?P<name>"
    r"[A-Za-zĂÂÎȘȚăâîșț][A-Za-zĂÂÎȘȚăâîșț'\-]{1,30}"
    r"(?:[ \t]+[A-Za-zĂÂÎȘȚăâîșț][A-Za-zĂÂÎȘȚăâîșț'\-]{1,30}){1,2}"
    r")$"
)


def _normalize_key(key: str) -> str:
    return re.sub(r"[\s\-_]+", "", key.strip().lower())


def _truncate_text(text: str, limit: int = MAX_LOG_STR_LEN) -> str:
    if len(text) <= limit:
        return text
    return f"{text[:limit]}...(truncated:{len(text)-limit} chars)"


def _preserve_quotes(raw_value: str, masked: str) -> str:
    v = raw_value.strip()
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        return f'"{masked}"'
    if len(v) >= 2 and v[0] == "'" and v[-1] == "'":
        return f"'{masked}'"
    return masked


def _mask_email(text: str) -> str:
    return EMAIL_RE.sub("[REDACTED_EMAIL]", text)


def _mask_phone(text: str) -> str:
    def repl(match: re.Match) -> str:
        raw = match.group(0)
        digits = re.sub(r"\D", "", raw)

        if len(digits) < 9 or len(digits) > 15:
            return raw
        if DATE_LIKE_RE.match(raw.strip()):
            return raw
        if not raw.lstrip().startswith(("+", "0", "(")):
            return raw

        return "[REDACTED_PHONE]"

    return PHONE_CANDIDATE_RE.sub(repl, text)


def _mask_token_like(text: str) -> str:
    text = BEARER_RE.sub("Bearer [REDACTED_TOKEN]", text)
    text = OPENAI_KEY_RE.sub("sk-[REDACTED]", text)
    return text


def _mask_policy_id(text: str) -> str:
    def strict_repl(match: re.Match) -> str:
        prefix = match.group("prefix")
        suffix = match.group("suffix")
        visible_suffix = suffix[-4:] if len(suffix) > 4 else suffix
        return f"{prefix}-[REDACTED]-{visible_suffix}"

    def generic_repl(match: re.Match) -> str:
        prefix = match.group("prefix")
        part2 = match.group("part2")
        visible_suffix = part2[-4:] if len(part2) > 4 else part2
        return f"{prefix}-[REDACTED]-{visible_suffix}"

    text = POLICY_ID_RE.sub(strict_repl, text)
    text = GENERIC_ID_NUM_NUM_RE.sub(generic_repl, text)
    return text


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


def _mask_password_context(text: str) -> str:
    def json_repl(match: re.Match) -> str:
        prefix = match.group("prefix")
        secret = match.group("secret")
        if secret.startswith('"'):
            return f'{prefix}"[REDACTED_PASSWORD]"'
        if secret.startswith("'"):
            return f"{prefix}'[REDACTED_PASSWORD]'"
        return f"{prefix}[REDACTED_PASSWORD]"

    text = JSON_PASSWORD_RE.sub(json_repl, text)

    def repl(match: re.Match) -> str:
        return f"{match.group('label')} [REDACTED_PASSWORD]"

    return PASSWORD_CONTEXT_RE.sub(repl, text)


def _mask_token_context(text: str) -> str:
    def repl(match: re.Match) -> str:
        return (
            f"{match.group('label')}"
            f"{match.group('gap')}{match.group('sep')}{match.group('post')}"
            f"[REDACTED_TOKEN]"
        )

    return TOKEN_CONTEXT_RE.sub(repl, text)


def _mask_policy_id_context(text: str) -> str:
    def repl(match: re.Match) -> str:
        label = match.group("label")
        raw = match.group("value")
        return f"{label} {_mask_policy_id_value(raw)}"

    return POLICY_ID_CONTEXT_RE.sub(repl, text)


def _mask_name_context(text: str) -> str:
    def repl(match: re.Match) -> str:
        return f"{match.group(1)} [REDACTED_NAME]"

    return NAME_CONTEXT_RE.sub(repl, text)


def _mask_bare_name_lines(text: str) -> str:
    return BARE_NAME_LINE_RE.sub("[REDACTED_NAME]", text)


def _mask_kv_context(text: str) -> str:
    def repl(match: re.Match) -> str:
        raw_label = match.group("label")
        norm = _normalize_key(raw_label)
        raw_value = match.group("value")
        stripped = raw_value.strip().strip('"').strip("'")

        if norm in POLICY_ID_KEYS:
            masked = _mask_policy_id_value(stripped)
        elif norm in NAME_KEYS:
            masked = "[REDACTED_NAME]"
        elif norm in EMAIL_KEYS:
            masked = "[REDACTED_EMAIL]"
        elif norm in PHONE_KEYS:
            masked = "[REDACTED_PHONE]"
        elif norm in PASSWORD_KEYS:
            masked = "[REDACTED_PASSWORD]"
        elif norm in TOKEN_KEYS:
            masked = "[REDACTED_TOKEN]"
        elif norm in SECRET_KEYS:
            masked = "[REDACTED]"
        else:
            return match.group(0)

        q = match.group("q") or ""
        return (
            f"{q}{raw_label}{q}"
            f"{match.group('gap')}{match.group('sep')}{match.group('post')}"
            f"{_preserve_quotes(raw_value, masked)}"
        )

    return KV_CONTEXT_RE.sub(repl, text)


def sanitize_free_text(text: str) -> str:
    text = _mask_kv_context(text)
    text = _mask_password_context(text)
    text = _mask_token_context(text)
    text = _mask_policy_id_context(text)
    text = _mask_name_context(text)
    text = _mask_bare_name_lines(text)
    text = _mask_token_like(text)
    text = _mask_email(text)
    text = _mask_policy_id(text)
    text = _mask_phone(text)
    text = _truncate_text(text)
    return text


def sanitize_log_value(value: Any, depth: int = 0) -> Any:
    if depth > MAX_LOG_DEPTH:
        return "[TRUNCATED_DEPTH]"

    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            key = str(k)
            norm = _normalize_key(key)

            if norm in POLICY_ID_KEYS:
                out[key] = _mask_policy_id_value(v)
            elif norm in NAME_KEYS:
                out[key] = "[REDACTED_NAME]"
            elif norm in EMAIL_KEYS:
                out[key] = "[REDACTED_EMAIL]"
            elif norm in PHONE_KEYS:
                out[key] = "[REDACTED_PHONE]"
            elif norm in PASSWORD_KEYS:
                out[key] = "[REDACTED_PASSWORD]"
            elif norm in TOKEN_KEYS:
                out[key] = "[REDACTED_TOKEN]"
            elif norm in SECRET_KEYS:
                out[key] = "[REDACTED]"
            elif norm in SENSITIVE_KEYS:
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
        items = value[:MAX_LOG_LIST_ITEMS]
        out = tuple(sanitize_log_value(v, depth + 1) for v in items)
        if len(value) > MAX_LOG_LIST_ITEMS:
            return out + (f"[TRUNCATED_TUPLE:{len(value)-MAX_LOG_LIST_ITEMS}]",)
        return out

    if isinstance(value, bytes):
        return sanitize_free_text(value.decode("utf-8", errors="replace"))

    if isinstance(value, str):
        return sanitize_free_text(value)

    return value
