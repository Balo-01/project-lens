from __future__ import annotations
from typing import TypedDict, Literal, Optional, Dict, Any, List


Role = Literal["assistant", "user"]
SCHEMA_VERSION_V1 = 1


class StoredMessage(TypedDict):
    """Canonical persisted message shape."""
    role: Role
    message: str
    timestamp: str


class ConversationHistoryV1(TypedDict):
    """Canonical persisted conversation shape (schema v1)."""
    schema_version: Literal[1]
    session_id: str
    user_id: Optional[str]
    messages: List[StoredMessage]


class TrackedMessage(TypedDict):
    """
    Message returned by tracker after validation.
    Keeps session/user metadata for callers that need it.
    """
    session_id: str
    user_id: Optional[str]
    role: Role
    message: str
    timestamp: str


class UiMessage(TypedDict):
    """UI/model-friendly shape used by callers (`role` + `content`)."""
    role: Role
    content: str


def empty_conversation(session_id: str, user_id: Optional[str]) -> ConversationHistoryV1:
    """Create an empty schema-v1 conversation payload."""
    return {
        "schema_version": SCHEMA_VERSION_V1,
        "session_id": session_id,
        "user_id": user_id,
        "messages": [],
    }


def _normalize_role(value: Any) -> Role:
    return value if value in ("assistant", "user") else "user"


def _normalize_message(raw: Dict[str, Any]) -> StoredMessage:
    content = raw.get("message")
    if not isinstance(content, str):
        legacy_content = raw.get("content")
        content = legacy_content if isinstance(legacy_content, str) else ""

    timestamp = raw.get("timestamp")
    if not isinstance(timestamp, str):
        timestamp = ""

    return {
        "role": _normalize_role(raw.get("role")),
        "message": content,
        "timestamp": timestamp,
    }


def adapt_conversation_to_v1(
    raw: Dict[str, Any], session_id_hint: str, user_id_hint: Optional[str] = None
) -> ConversationHistoryV1:
    """
    Normalize legacy or partial payloads into schema-v1 payload.
    This keeps old records readable without an offline migration job.
    """
    raw_session_id = raw.get("session_id")
    session_id = raw_session_id if isinstance(raw_session_id, str) and raw_session_id else session_id_hint

    raw_user_id = raw.get("user_id")
    user_id = raw_user_id if isinstance(raw_user_id, str) else user_id_hint

    raw_messages = raw.get("messages")
    messages: List[StoredMessage] = []
    if isinstance(raw_messages, list):
        for item in raw_messages:
            if isinstance(item, dict):
                messages.append(_normalize_message(item))

    return {
        "schema_version": SCHEMA_VERSION_V1,
        "session_id": session_id,
        "user_id": user_id,
        "messages": messages,
    }


def to_ui_messages(history: ConversationHistoryV1) -> List[UiMessage]:
    """Project persisted conversation to UI/model shape."""
    return [{"role": m["role"], "content": m["message"]} for m in history["messages"]]
