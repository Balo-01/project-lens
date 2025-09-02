class ModelConfig:
  """
      Configuration settings for the language model.

      Attributes:
          MODEL (str): The model name to use.
          MODEL_PROVIDER (str): The provider of the model.
          OPTION (str): The mode of operation, e.g., 'VANILLA' or 'LANGCHAIN'.

          TEMPERATURE (float): Sampling temperature for model output.
          TOP_P (float): Nucleus sampling parameter.
          MAX_TOKENS (int): Maximum number of tokens in the response.
  """
  MODEL = "gpt-4o-mini"
  MODEL_PROVIDER = "openai"
  OPTION = "LANGCHAIN"  # VANILLA OR LANGCHAIN

  # Model specific info
  TEMPERATURE = 0.7
  TOP_P = 1.0
  MAX_TOKENS = 1000

class LoggerConfig:
  """
      Configuration settings for application logging.

      Attributes:
          LOG_NAME (str): Name of the logger.
          LOG_FILE (str): Path to the log file.
          LOG_LEVEL (int): Logging level (e.g., 40 for ERROR, 20 for INFO).
  """
  LOG_NAME_INFO = "chatbot-info"
  LOG_NAME_ERROR = "chatbot-error"

  LOG_FILE_INFO = 'chatbot_info.log'
  LOG_FILE_ERROR = "chat_errors.log"
