from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

# Settings class defines environment variables we expect
class Settings(BaseSettings):
    openai_api_key: str = Field(...)   # must exist in .env as OPENAI_API_KEY

    # Configuration telling Pydantic where to load env vars from
    model_config = SettingsConfigDict(
        env_file=".env",       # load from a file named .env in project root
        case_sensitive=False,  # allow OPENAI_API_KEY or openai_api_key
    )

# Create a singleton instance that loads settings immediately
settings = Settings()
