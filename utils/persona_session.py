from __future__ import annotations
from typing import List, Dict, Optional

# Import the existing chat processing function from your project.
# This function talks to the underlying model and returns a reply.
from utils.chat_utils import process_question

# Import the PersonaManager which handles persona switching and tone application.
from utils.persona_manager import PersonaManager

class PersonaSession:
    """
    Persona-aware session that wraps around the existing process_question(...).
    It manages the persona state, intercepts persona commands, and stores
    conversation history in the same format used by your Streamlit app.
    """

    def __init__(self, model, system_prompt: str, messages: Optional[List[Dict]] = None) -> None:
        # The model instance (OpenAI client or LangChain model)
        self.model = model

        # System prompt to guide the assistant's behavior
        self.system_prompt = system_prompt

        # Conversation history (list of dicts with role/content)
        self.messages: List[Dict] = messages or []

        # Persona manager instance to handle switching and tone application
        self.pm = PersonaManager()

    def handle(self, user_text: str) -> str:
        """
        Main entry point: process a new user message.
        - First, check if the input is a persona status command.
        - Then, check if it is a persona switch command.
        - Otherwise, prefix the tone instructions and forward the message
          to the existing process_question function.
        Returns the assistant's reply string.
        """

        # 0) Status command (e.g., "/persona status")
        status = self.pm.try_status(user_text)
        if status:
            # Log the user request and assistant's status reply into history
            self.messages.append({"role": "user", "content": user_text})
            self.messages.append({"role": "assistant", "content": status})
            return status

        # 1) Persona switch command (e.g., "/persona broker")
        switched = self.pm.try_switch(user_text)
        if switched:
            # Add both user message and confirmation reply to history
            self.messages.append({"role": "user", "content": user_text})
            self.messages.append({"role": "assistant", "content": switched})
            return switched

        # 2) Normal conversation turn
        # Prefix the user message with persona-specific tone instructions
        toned = self.pm.apply_tone(user_text)

        # Save the original user input (not the toned version) into history
        self.messages.append({"role": "user", "content": user_text})

        # Call the existing process_question function to get the assistant reply
        reply = process_question(
            toned,                 # input with tone prefix for the model
            self.model,            # model instance
            self.system_prompt,    # system prompt string
            self.messages,         # conversation history
        )

        # Save the assistant reply into history
        self.messages.append({"role": "assistant", "content": reply})
        return reply

    def get_history(self) -> List[Dict]:
        """Return the full conversation history in UI-friendly format."""
        return self.messages

    def get_persona(self) -> str:
        """Return the current active persona name."""
        return self.pm.state.current
