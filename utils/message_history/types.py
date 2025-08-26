from __future__ import annotations
from typing import TypedDict, Literal, Optional, NotRequired, Dict, Any


Role = Literal["assistant", "user"]

class Message(TypedDict):
    """Structure for chat messages"""
    session_id: str
    user_id: Optional[str]
    role: Role
    message: str
    timestamp: str
