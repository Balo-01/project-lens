from pydantic import SecretStr, BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ModelConfig(BaseSettings):
    model: str = "gpt-4o-mini"
    temperature: float = 0.7
    max_tokens: int = 250
    top_p: float = 0.5
    presence_penalty: float = 1.0
    frequency_penalty: float = 1.0
    api_key: SecretStr | None = Field(default=None, alias="OPENAI_API_KEY")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

class PromptConfig(BaseModel):
    instructions: str = (
        "Your name is ProjectLens. "
        "You are a friendly and helpful insurance assistant. "
        "Respond in a friendly, clear and concise manner. "
        "Behavior: Only answer when you're confident. "
        "Do not make up facts or invent information. "
        "If not sure, admit that you don't know and ask more questions."
    )
    memory_span: int = 10  # Number of exchanges to remember


class LoggerConfig(BaseModel):
    log_name: str = "chatbot"
    log_file: str = "chat_errors.log"
    log_level: int = 40
