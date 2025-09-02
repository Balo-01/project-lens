
class ModelConfig:

  MODEL = "gpt-4o-mini"
  OPTION = "LANGCHAIN"  # sau "LANGCHAIN"

  # Model specific info
  TEMPERATURE = 0.7
  TOP_P = 1.0
  MAX_TOKENS = 200
  PRESENCE_PENALTY = 1.0
  FREQUENCY_PENALTY = 1.0

  # Files
  CHAT_SUCCESS_LOG = "file1.log"
  CHAT_ERROR_LOG = "file2.log"
