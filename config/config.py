class ModelConfig:
  MODEL = "gpt-4o-mini"
  MODEL_PROVIDER = "openai"
  OPTION = "VANILLA"  # VANILLA OR LANGCHAIN

  # Model specific info
  TEMPERATURE = 0.7
  TOP_P = 1.0
  MAX_TOKENS = 1000

class LoggerConfig:
  LOG_NAME = "chatbot"
  LOG_FILE = "logs/chat_errors.log"
  LOG_LEVEL = 40  # Default to ERROR level, turn to 20 for INFO (happy cases)
