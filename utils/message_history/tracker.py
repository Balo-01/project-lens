from __future__ import annotations
from typing import Optional, List, Dict
from datetime import datetime, timezone

from .history_store import HistoryStore

_ALLOWED_ROLES = {"assistant", "user"}

class ChatHistoryTracker:

    """Orchestrates chat history:
    --validates roles
    --attaches session_id, user_id, timestamp
    --delegates storage to HistoryStore while keeping the insertion order"""

    def __init__(self, store: HistoryStore) -> None:
        self.store = store

    def _now(self) -> str:
        """Returns the current time in ISO 8601 format with UTC timezone"""
        return datetime.now(timezone.utc).isoformat()
    
    def add_message(
            self,
            user_id: Optional[str],
            session_id: str,
            role: str,
            message: str,) -> Dict:
        """Adds a message to the chat history
        
        retrns stored message with metadata (timestamp, ids)
        raises ValueError if if role is invalid or message is empty"""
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
        """Return based on insertion order the messages for a session"""
        return self.store.list_messages(user_id, session_id)