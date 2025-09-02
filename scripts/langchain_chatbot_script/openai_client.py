from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from .config import PromptConfig


def build_prompt(prompt_config: PromptConfig) -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages(
        [
            ("system", prompt_config.instructions),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{user_input}"),
        ]
    )
