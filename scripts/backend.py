# backend.py
from __future__ import annotations
from pathlib import Path
from typing import Optional, List, Dict
import json

# Contract & orchestrator
from utils.message_history.history_store import HistoryStore
from utils.message_history.tracker import ChatHistoryTracker

# Low-level JSON utils
from utils.json_chat_memory import (
    initialize_conversation_file,
    load_conversation_from_json,
)

# (optional) if you also have save_message_to_json, we avoid using it to preserve the timestamp from the tracker

# -------------------- Storage adapter --------------------


class JsonFileHistoryStore(HistoryStore):
    """
    Implements HistoryStore over JSON files (one file per session_id),
    using utility functions from json_chat_memory.py.
    """

    def __init__(self, base_dir: str = "conversations") -> None:
        self.base = Path(base_dir)
        self.base.mkdir(parents=True, exist_ok=True)

    def _file(self, session_id: str) -> Path:
        return self.base / f"{session_id}.json"

    def append(self, user_id: Optional[str], session_id: str, message: Dict) -> None:
        fp = self._file(session_id)
        if not fp.exists():
            initialize_conversation_file(str(fp), session_id, user_id or "anonymous")

        data = load_conversation_from_json(str(fp))
        data.setdefault("session_id", session_id)
        data.setdefault("user_id", user_id)
        data.setdefault("messages", [])
        # we preserve the exact structure from message_history.types.Message (role/message/timestamp)
        data["messages"].append(
            {
                "role": message["role"],
                "message": message["message"],
                "timestamp": message["timestamp"],
            }
        )
        fp.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def list_messages(self, user_id: Optional[str], session_id: str) -> List[Dict]:
        fp = self._file(session_id)
        data = load_conversation_from_json(str(fp))
        msgs = data.get("messages", [])
        # map to the simplified format required by the UI/OpenAI: {"role", "content"}
        return [
            {"role": m.get("role", "user"), "content": m.get("message", "")}
            for m in msgs
        ]

    # extra helper for resetting a conversation
    def clear(self, session_id: str) -> int:
        fp = self._file(session_id)
        if not fp.exists():
            return 0
        data = load_conversation_from_json(str(fp))
        n = len(data.get("messages", []))
        skeleton = {
            "session_id": data.get("session_id", session_id),
            "user_id": data.get("user_id", None),
            "messages": [],
        }
        fp.write_text(json.dumps(skeleton, indent=2), encoding="utf-8")
        return n


# Global instances easily used by app.py
_store = JsonFileHistoryStore(base_dir="conversations")
_tracker = ChatHistoryTracker(_store)

# -------------------- UI-facing functions --------------------


def save_message(
    session_id: str, role: str, content: str, user_id: Optional[str] = None
) -> Dict:
    """
    Validates, timestamps, and persists a message (user or assistant).
    Returns the saved message (with metadata).
    """
    return _tracker.add_message(
        user_id=user_id, session_id=session_id, role=role, message=content
    )


def load_history(session_id: str, user_id: Optional[str] = None) -> List[Dict]:
    """
    Loads message history (ordered) mapped to role/content – ready for UI or model input.
    """
    return _store.list_messages(user_id, session_id)


def reset_session(session_id: str) -> int:
    """
    Clears the message history for the given session_id and returns the number of deleted messages.
    """
    return _store.clear(session_id)
