import json
import os
from datetime import datetime
import random
from typing import Optional

from utils.message_history.types import (
    ConversationHistoryV1,
    SCHEMA_VERSION_V1,
    StoredMessage,
    adapt_conversation_to_v1,
    empty_conversation,
)


def generate_filename() -> str:
    """
    Generate a unique filename for a JSON file using the current timestamp and a random ID.
    Returns:
        str: The generated filename in the format 'YYYY-MM-DD_HH-MM-SS_randomid.json'.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")  # Current date and time
    random_id = str(random.randint(1000, 9999))  # Random ID for uniqueness
    filename = f"{timestamp}_{random_id}.json"  # Final filename
    return filename


def _infer_session_id(filepath: str) -> str:
    filename = os.path.basename(filepath)
    stem, _ = os.path.splitext(filename)
    return stem or "unknown-session"


def initialize_conversation_file(
    filepath: str, session_id: str, user_id: Optional[str]
) -> None:
    """
    Initialize a JSON file for a conversation session with session and user identifiers.
    Args:
        filepath (str): The path to the JSON file to be created or initialized.
        session_id (str): Unique identifier for the conversation session.
        user_id (Optional[str]): Unique identifier for the user.
    Returns:
        None: This function does not return anything.
    """
    if not os.path.exists(filepath):
        save_conversation_to_json(filepath, empty_conversation(session_id, user_id))


def save_conversation_to_json(
    filepath: str, conversation: ConversationHistoryV1
) -> None:
    """
    Persist conversation payload using the canonical schema-v1 contract.
    """
    normalized = adapt_conversation_to_v1(
        raw=dict(conversation),
        session_id_hint=conversation["session_id"],
        user_id_hint=conversation.get("user_id"),
    )
    # Always write explicit version to make schema evolution predictable.
    normalized["schema_version"] = SCHEMA_VERSION_V1

    parent = os.path.dirname(filepath)
    if parent:
        os.makedirs(parent, exist_ok=True)

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(normalized, f, indent=2)


def save_message_to_json(filepath: str, role: str, message: str) -> None:
    """
    Save a message to a JSON file, appending it to the 'messages' list with a timestamp and role.
    Args:
        filepath (str): The path to the JSON file where the message will be saved.
        role (str): The role of the sender (e.g., "user" or "assistant").
        message (str): The actual message content to be saved.
    Raises:
        FileNotFoundError: If the JSON file does not exist.
    Returns:
        None: This function does not return anything.
    """
    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )  # Current timestamp for the message
    normalized_role = role if role in ("assistant", "user") else "user"
    new_entry: StoredMessage = {
        "role": normalized_role,  # Role of the sender (e.g., "user" or "assistant")
        "timestamp": timestamp,  # Timestamp of when the message was sent
        "message": message,  # The actual message content
    }

    # Ensure the file exists before trying to append a message
    if not os.path.exists(filepath):
        raise FileNotFoundError("Fisierul JSON nu a fost initializat.")

    conversation = load_conversation_from_json(filepath)
    conversation["messages"].append(new_entry)
    save_conversation_to_json(filepath, conversation)


def load_conversation_from_json(
    filepath: str,
    session_id_hint: Optional[str] = None,
    user_id_hint: Optional[str] = None,
) -> ConversationHistoryV1:
    """
    Load a conversation from a JSON file, returning its contents as a dictionary.
    If the file does not exist, returns a default empty conversation structure.
    Args:
        filepath (str): The path to the JSON file containing the conversation.
    Returns:
        ConversationHistoryV1: Canonical schema-v1 conversation payload.
    """
    # If the file doesn't exist, return a default empty conversation structure
    resolved_session_id = session_id_hint or _infer_session_id(filepath)
    if not os.path.exists(filepath):
        return empty_conversation(resolved_session_id, user_id_hint)

    # Open the file and normalize to schema-v1
    with open(filepath, "r", encoding="utf-8") as f:
        try:
            raw = json.load(f)
        except json.JSONDecodeError:
            raw = {}

    if not isinstance(raw, dict):
        raw = {}

    return adapt_conversation_to_v1(
        raw=raw,
        session_id_hint=resolved_session_id,
        user_id_hint=user_id_hint,
    )
