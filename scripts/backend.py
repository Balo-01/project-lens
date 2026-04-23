# backend.py
from __future__ import annotations
from pathlib import Path
from config.paths import CONVERSATIONS_DIR
from typing import Optional, List

# Contract & orchestrator
from utils.message_history.history_store import HistoryStore
from utils.message_history.tracker import ChatHistoryTracker
from utils.message_history.types import (
    StoredMessage,
    TrackedMessage,
    UiMessage,
    empty_conversation,
    to_ui_messages,
)

# Low-level JSON utils
from utils.json_chat_memory import (
    initialize_conversation_file,
    load_conversation_from_json,
    save_conversation_to_json,
)

# (optional) if you also have save_message_to_json, we avoid using it to preserve the timestamp from the tracker

# -------------------- Storage adapter --------------------


class JsonFileHistoryStore(HistoryStore):
    """
    Implements HistoryStore over JSON files (one file per session_id),
    using utility functions from json_chat_memory.py.
    """

    def __init__(self, base_dir: str = CONVERSATIONS_DIR) -> None:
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

    def append(
        self, user_id: Optional[str], session_id: str, message: StoredMessage
    ) -> None:
        """
            Appends a message to the conversation history for the given session.

            Args:
                user_id (Optional[str]): The ID of the user sending the message.
                session_id (str): The session identifier.
                message (StoredMessage): The canonical message payload.

            Returns:
                None
            """
        fp = self._file(session_id)
        resolved_user_id = user_id or "anonymous"
        if not fp.exists():
            initialize_conversation_file(str(fp), session_id, resolved_user_id)

        data = load_conversation_from_json(
            str(fp), session_id_hint=session_id, user_id_hint=user_id
        )
        if data.get("user_id") is None and user_id is not None:
            data["user_id"] = user_id

        data["messages"].append(message)
        save_conversation_to_json(str(fp), data)

    def list_messages(self, user_id: Optional[str], session_id: str) -> List[UiMessage]:
        """
            Retrieves the list of messages for a given session, formatted for UI or model input.

            Args:
                user_id (Optional[str]): The ID of the user.
                session_id (str): The session identifier.

            Returns:
                List[UiMessage]: A list of message dictionaries with 'role' and 'content' keys.
            """
        fp = self._file(session_id)
        data = load_conversation_from_json(
            str(fp), session_id_hint=session_id, user_id_hint=user_id
        )
        return to_ui_messages(data)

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
        data = load_conversation_from_json(str(fp), session_id_hint=session_id)
        n = len(data.get("messages", []))
        skeleton = empty_conversation(
            session_id=data.get("session_id", session_id),
            user_id=data.get("user_id"),
        )
        save_conversation_to_json(str(fp), skeleton)
        return n


_store: JsonFileHistoryStore | None = None
_tracker: ChatHistoryTracker | None = None


def setup_history_backend(base_dir: str = CONVERSATIONS_DIR) -> None:
    global _store, _tracker
    if _store is None:
        _store = JsonFileHistoryStore(base_dir=base_dir)
    if _tracker is None:
        _tracker = ChatHistoryTracker(_store)


def _require_store() -> JsonFileHistoryStore:
    if _store is None:
        raise RuntimeError(
            "history backend is not initialized. Call setup_history_backend() from the application entry point first."
        )
    return _store


def _require_tracker() -> ChatHistoryTracker:
    if _tracker is None:
        raise RuntimeError(
            "history backend is not initialized. Call setup_history_backend() from the application entry point first."
        )
    return _tracker

# -------------------- UI-facing functions --------------------


def save_message(
    session_id: str, role: str, content: str, user_id: Optional[str] = None
) -> TrackedMessage:
    """
    Validates, timestamps, and persists a message (user or assistant).
    Returns the saved message (with metadata).
    """
    return _require_tracker().add_message(
        user_id=user_id, session_id=session_id, role=role, message=content
    )


def load_history(session_id: str, user_id: Optional[str] = None) -> List[UiMessage]:
    """Loads message history mapped to role/content for UI/model input."""
    return _require_store().list_messages(user_id, session_id)


def reset_session(session_id: str) -> int:
    """
    Clears the message history for the given session_id and returns the number of deleted messages.
    """
    return _require_store().clear(session_id)


