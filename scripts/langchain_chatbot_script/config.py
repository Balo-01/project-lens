from pydantic import (SecretStr,
                      BaseModel,
                      Field,
                      PositiveInt,
                      model_validator)
from pydantic_settings import BaseSettings, SettingsConfigDict


class ModelConfig(BaseSettings):
    model: str = "gpt-4o-mini"
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    top_p: float = Field(default=1.0, ge=0.0, le=1.0)
    max_tokens: PositiveInt = 250
    presence_penalty: float = Field(default=1.0, ge=-2.0, le=2.0)
    frequency_penalty: float = Field(default=1.0, ge=-2.0, le=2.0)
    api_key: SecretStr | None = Field(default=None, alias="OPENAI_API_KEY")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @model_validator(mode="after")
    def check_exclusivity(self):
        temp_active = self.temperature != 1.0
        top_p_active = self.top_p != 1.0
        if temp_active and top_p_active:
            raise ValueError(
                "You can only use one at a time: temperature OR top_p."
            )
        return self


class PromptConfig(BaseModel):
    instructions: str = (
        "Your name is ProjectLens. "
        "You are a friendly and helpful insurance assistant. "
        "Respond in a friendly, clear and concise manner. "
        "Behavior: Only answer when you're confident. "
        "Do not make up facts or invent information. "
        "If not sure, admit that you don't know and ask more questions."
    )
    memory_span: PositiveInt = 10  # Number of exchanges to remember


class LoggerConfig(BaseModel):
    log_name: str = "chatbot"
    log_file: str = "chat_errors.log"
    log_level: PositiveInt = 40  # Default to ERROR level, turn to 20 for INFO (happy cases)

    @model_validator(mode="after")
    def check_log_level(self):
        allowed = {10, 20, 30, 40, 50}
        if self.log_level not in allowed:
            raise ValueError(f"Invalid log level: {self.log_level}.")
        return self
