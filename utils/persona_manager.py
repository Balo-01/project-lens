from __future__ import annotations
import logging
import re
import zlib
from dataclasses import dataclass
from typing import Optional

# ---------- Persona Codes ----------
# Each allowed persona has a unique code.
# "default" is the neutral state, not directly switchable by trigger.
_PERSONA_CODES = {
    "default": "0000",
    "broker": "1001",
    "policyholder": "1002",
    "prospect": "1003",
}

# ---------- Logging ----------
# Logger will write persona changes to a file called persona_audit.log.
def build_persona_logger() -> logging.Logger:
    logger = logging.getLogger("persona_logger")
    if logger.handlers:
        return logger  # reuse existing logger if already set up

    logger.setLevel(logging.INFO)
    fh = logging.FileHandler("persona_audit.log", encoding="utf-8")
    fmt = logging.Formatter("%(asctime)s - %(message)s")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    return logger

# ---------- Helpers ----------
def _normalize_role(raw: str) -> str:
    """Normalize role name to title case (e.g., 'broker' -> 'Broker')."""
    raw = (raw or "").strip(" .,:;")
    words = re.split(r"\s+", raw)
    return " ".join(w.capitalize() for w in words) or "Default"

def persona_code_for(persona: str) -> str:
    """Return persona code for a given role. Generate deterministic code for unknown ones."""
    key = persona.strip().lower()
    if key in _PERSONA_CODES:
        return _PERSONA_CODES[key]
    # Deterministic fallback for unknown roles
    val = (zlib.adler32(key.encode("utf-8")) % 9000) + 1000
    return f"{val:04d}"

# ---------- Triggers ----------
# Build a regex pattern that matches only the allowed roles.
# Supported triggers:
#   - /persona <role>
#   - (please) talk to me as a/an <role>
_ALLOWED_ROLES = tuple(sorted(k for k in _PERSONA_CODES.keys() if k != "default"))
_ALLOWED_ALT = "|".join(re.escape(r) for r in _ALLOWED_ROLES)

_SWITCH_RE = re.compile(
    rf"""
    ^\s*(?:
        /persona\s+(?P<role1>{_ALLOWED_ALT})\s*[\.\!\?]*\s*$ |    # /persona broker
        (?:.*?\b)?talk\s+to\s+me\s+as\s+(?:a|an)\s+(?P<role2>{_ALLOWED_ALT})\s*[\.\!\?]*\s*$   # talk to me as a broker
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

# Only /persona status command is supported for checking current persona.
_STATUS_RE = re.compile(
    r"^\s*/persona\s+status\s*$",
    re.IGNORECASE,
)

# ---------- Tone Generation ----------
def tone_prefix_for(persona: str) -> str:
    """Return the instruction prefix that sets the model's persona tone."""
    code = persona_code_for(persona)
    lower = persona.lower()

    if lower == "broker":
        return (
            "Instructions: You are speaking to a broker. "
            "Always reply in 60 words or more. "
            "Use formal, professional phrasing with full sentences. "
            "Structure responses with paragraphs or bullet points. "
            "Business and insurance terminology is acceptable. "
            "Maintain a precise, trustworthy, and detailed style. "
            "Answer concisely and be numbers-focused. "
            f"Persona code: {code} \n\n"
        )
    if lower == "policyholder":
        return (
            "Instructions: You are speaking to a policyholder."
            "Always answer in 3 or fewer short sentences."
            "Recommended use of sequencing like 'Step 1', 'Step 2', etc."
            "Avoid jargon, abbreviations, or complicated technical terms."
            "Use plain, everyday words and active voice."
            "Keep the message professional, simple, and direct."
            f"Persona code: {code} \n\n"
            
        )
    if lower == "prospect":
        return (
            "Instructions: You are speaking to a prospect. "
            "Always reply in 30 words or fewer. "
            "Use bullets or emojis, where appropriate, to enhance clarity. "
            "Keep the tone professional, approachable, and conversational. "
            "Focus on benefits, use simple positive language, and prefer short sentences. "
            f"Persona code: {code} \n\n"
            
        )

    # Generic fallback for unexpected roles
    return (
        "Instruction: You are a basic assistant. "
        "Ask the user to choose what type of user he identifies as: policyholder, prospect or broker. "
        f"Persona code: {code}\n\n"
    )

# ---------- State + Manager ----------
@dataclass
class PersonaState:
    current: str = "Default"  # track the active persona role

class PersonaManager:
    def __init__(self, logger: Optional[logging.Logger] = None) -> None:
        # set initial persona to Default and initialize logger
        self.state = PersonaState()
        self._logger = logger or build_persona_logger()

    def try_status(self, text: str) -> Optional[str]:
        """If text is /persona status, return the current persona info."""
        if not text or not _STATUS_RE.search(text):
            return None
        role = self.state.current
        code = persona_code_for(role)
        return f"Current persona: {role} (code {code})."

    def try_switch(self, text: str) -> Optional[str]:
        """If text matches a persona trigger, update state and log it."""
        m = _SWITCH_RE.search(text or "")
        if not m:
            return None
        new_raw = m.group("role1") or m.group("role2") or ""
        new_persona = _normalize_role(new_raw)

        # only switch if role is defined in persona codes
        if new_persona.lower() not in _PERSONA_CODES:
            return None

        old_persona = self.state.current
        self.state.current = new_persona

        # log the persona change event
        try:
            self._logger.info("persona_change from=%s to=%s", old_persona, new_persona)
        except Exception:
            pass

        return f"Got it — switching to {new_persona} persona."

    def apply_tone(self, user_text: str) -> str:
        """Prefix user input with persona-specific instructions."""
        return f"{tone_prefix_for(self.state.current)}{user_text}"
