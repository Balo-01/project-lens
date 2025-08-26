from __future__ import annotations
from typing import Protocol, List, Dict, Optional

class HistoryStore(Protocol):
    """Protocol for chat message storage implementations."""
    def append(self, user_id: Optional[str], session_id: str, message: Dict) -> None: ...
    def list_messages(self, user_id: Optional[str], session_id: str) -> List[Dict]: ...