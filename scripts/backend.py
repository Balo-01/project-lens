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
        """
            Initializes the history store with a base directory for conversation files.
        """
        self.base = Path(base_dir)
        self.base.mkdir(parents=True, exist_ok=True)

    def _file(self, session_id: str) -> Path:
        """
            Returns the file path for the given session_id.
        """
        return self.base / f"{session_id}.json"

    def append(self, user_id: Optional[str], session_id: str, message: Dict) -> None:
        """
            Appends a message to the conversation history for the given session.

            Args:
                user_id (Optional[str]): The ID of the user sending the message.
                session_id (str): The session identifier.
                message (Dict): The message dictionary containing role, message, and timestamp.

            Returns:
                None
            """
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
        """
            Retrieves the list of messages for a given session, formatted for UI or model input.

            Args:
                user_id (Optional[str]): The ID of the user.
                session_id (str): The session identifier.

            Returns:
                List[Dict]: A list of message dictionaries with 'role' and 'content' keys.
            """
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
        """
            Clears all messages for the given session and returns the number of deleted messages.

            Args:
                session_id (str): The session identifier.

            Returns:
                int: The number of messages that were deleted.
            """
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

def inject_policy_data(session_id: str, user_id: str = "system") -> int:
    """
    Loads policy_records.json and injects each record as a separate assistant message.
    Returns the number of policies added.
    """
    from pathlib import Path
    import json
    from datetime import datetime

    path = Path("data/policy_records.json")  # sau unde ai salvat fișierul
    if not path.exists():
        return 0

    with open(path, "r") as f:
        policies = json.load(f)

    for record in policies:
        msg = {
            "role": "assistant",
            "message": f"Policy Record:\n```json\n{json.dumps(record, indent=2)}\n```",
            "timestamp": datetime.now().isoformat()
        }
        _store.append(user_id, session_id, msg)

    return len(policies)
