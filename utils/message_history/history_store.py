from __future__ import annotations
from typing import Protocol, List, Dict, Optional

class HistoryStore(Protocol):
    """
    Protocol for chat message storage implementations.

    Defines the required methods for storing and retrieving chat messages.
    """
    def append(self, user_id: Optional[str], session_id: str, message: Dict) -> None:
    """
            Appends a message to the conversation history for the given session.

            Args:
                user_id (Optional[str]): The ID of the user sending the message.
                session_id (str): The session identifier.
                message (Dict): The message dictionary containing chat details.

            Returns:
                None
            """
        ...

    def list_messages(self, user_id: Optional[str], session_id: str) -> List[Dict]:
        """
                Appends a message to the conversation history for the given session.

                Args:
                    user_id (Optional[str]): The ID of the user sending the message.
                    session_id (str): The session identifier.
                    message (Dict): The message dictionary containing chat details.

                Returns:
                    None
                """
        ...