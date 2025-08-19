from dataclasses import dataclass


@dataclass
class ModelConfig:
    model: str = "gpt-4o-mini"
    temperature: float = 0.7
    max_tokens: int = 250
    top_p: float = 0.5
    presence_penalty: float = 1.0
    frequency_penalty: float = 1.0


@dataclass
class PromptConfig:
    instructions: str = (
        "Your name is ProjectLens. "
        "You are a friendly and helpful insurance assistant. "
        "Respond in a friendly, clear and concise manner. "
        "Behavior: Only answer when you're confident. "
        "Do not make up facts or invent information. "
        "If not sure, admit that you don't know and ask more questions."
    )
    memory_span: int = 10  # Number of exchanges to remember


@dataclass
class LoggerConfig:
    log_name: str = "chatbot"
    log_file: str = "chat_errors.log"
    log_level: int = 40
