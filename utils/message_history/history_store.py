from __future__ import annotations
from typing import Protocol, List, Optional

from .types import StoredMessage, UiMessage

class HistoryStore(Protocol):
    """
    Protocol for chat message storage implementations.

    Defines the required methods for storing and retrieving chat messages.
    """
    def append(
        self, user_id: Optional[str], session_id: str, message: StoredMessage
    ) -> None:
        """
        Appends a message to the conversation history for the given session.

        Args:
            user_id (Optional[str]): The ID of the user sending the message.
            session_id (str): The session identifier.
            message (StoredMessage): The canonical persisted message payload.

        Returns:
            None
        """
        ...

    def list_messages(self, user_id: Optional[str], session_id: str) -> List[UiMessage]:
        """
                Returns messages for the given session in UI/model shape.

                Args:
                    user_id (Optional[str]): The ID of the user sending the message.
                    session_id (str): The session identifier.
                Returns:
                    List[UiMessage]
                """
        ...
