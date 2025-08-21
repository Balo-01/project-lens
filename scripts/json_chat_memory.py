import json
import os
from datetime import datetime
import random


def generate_filename():
    """
    Generate a unique filename for a JSON file using the current timestamp and a random ID.
    Returns:
        str: The generated filename in the format 'YYYY-MM-DD_HH-MM-SS_randomid.json'.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")  # Current date and time
    random_id = str(random.randint(1000, 9999))               # Random ID for uniqueness
    filename = f"{timestamp}_{random_id}.json"                # Final filename
    return filename



def initialize_conversation_file(filepath, session_id, user_id):
    """
    Initialize a JSON file for a conversation session with session and user identifiers.
    Args:
        filepath (str): The path to the JSON file to be created or initialized.
        session_id (str): Unique identifier for the conversation session.
        user_id (str): Unique identifier for the user.
    Returns:
        None: This function does not return anything.
    """
    if not os.path.exists(filepath):
        data = {
            "session_id": session_id,  # Unique session identifier
            "user_id": user_id,        # Unique user identifier
            "messages": []             # List to store conversation messages
        }
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)  # Write the initial structure to the file


def save_message_to_json(filepath, role, message):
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
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # Current timestamp for the message
    new_entry = {
        "role": role,         # Role of the sender (e.g., "user" or "assistant")
        "timestamp": timestamp, # Timestamp of when the message was sent
        "message": message    # The actual message content
    }

    # Ensure the file exists before trying to append a message
    if not os.path.exists(filepath):
        raise FileNotFoundError("Fișierul JSON nu a fost inițializat.")

    # Open the file, load its data, append the new message, and save it back
    with open(filepath, 'r+') as f:
        data = json.load(f)                # Load existing conversation data
        data["messages"].append(new_entry) # Add the new message to the list
        f.seek(0)                          # Move to the start of the file for overwriting
        json.dump(data, f, indent=2)       # Write updated data back to the file
        f.truncate()                       # Remove any leftover data after the new end of file


def load_conversation_from_json(filepath):
    """
    Load a conversation from a JSON file, returning its contents as a dictionary.
    If the file does not exist, returns a default empty conversation structure.
    Args:
        filepath (str): The path to the JSON file containing the conversation.
    Returns:
        dict: A dictionary representing the conversation, with keys 'session_id', 'user_id', and 'messages'.
    """
    # If the file doesn't exist, return a default empty conversation structure
    if not os.path.exists(filepath):
        return {"session_id": None, "user_id": None, "messages": []}

    # Open the file and load its contents as a Python dictionary
    with open(filepath, 'r') as f:
        return json.load(f)