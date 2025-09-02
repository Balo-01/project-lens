from __future__ import annotations
from typing import Optional, List, Dict
from datetime import datetime, timezone

from .history_store import HistoryStore

_ALLOWED_ROLES = {"assistant", "user"}

class ChatHistoryTracker:

    """
    Manages chat message history by validating roles, attaching metadata, and delegating storage.

    Responsibilities:
        - Validates message roles ('assistant' or 'user').
        - Attaches session ID, user ID, and UTC timestamp to each message.
        - Delegates message storage and retrieval to a HistoryStore implementation.
        - Preserves insertion order of messages.
    """
    def __init__(self, store: HistoryStore) -> None:
        """
                Initializes the tracker with a HistoryStore instance.

                Args:
                    store (HistoryStore): The storage backend for chat messages.
                """
        self.store = store

    def _now(self) -> str:
        """
                Returns the current UTC time in ISO 8601 format.

                Returns:
                    str: The current timestamp.
        """
        return datetime.now(timezone.utc).isoformat()
    
    def add_message(
            self,
            user_id: Optional[str],
            session_id: str,
            role: str,
            message: str,) -> Dict:
        """
        Adds a validated message to the chat history with metadata.

        Args:
            user_id (Optional[str]): The user identifier.
            session_id (str): The session identifier.
            role (str): The role of the sender ('assistant' or 'user').
            message (str): The message content.

        Returns:
            Dict: The stored message with metadata.

        Raises:
            ValueError: If the role is invalid or the message is empty.
        """
        if role not in _ALLOWED_ROLES:
            raise ValueError(f"Invalid role: {role}")
        if not isinstance(message, str) or message.strip() == "":
            raise ValueError("Message must be non-empty str")
        
        msg: Dict = {
            "session_id": session_id,
            "user_id": user_id,
            "role": role,
            "message": message,
            "timestamp": self._now(),
        }
        self.store.append(user_id, session_id, msg)
        return msg
    
    def get_history(
            self,
            user_id: Optional[str],
            session_id: str) -> List[Dict]:
        """
        Retrieves all messages for a session in insertion order.

        Args:
            user_id (Optional[str]): The user identifier.
            session_id (str): The session identifier.

        Returns:
            List[Dict]: List of message dictionaries for the session.
        """
        return self.store.list_messages(user_id, session_id)