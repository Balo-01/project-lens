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
  OPTION = "VANILLA"  # VANILLA OR LANGCHAIN

  # Model specific info
  TEMPERATURE = 0.7
  TOP_P = 1.0
  MAX_TOKENS = 1000

  BLOCK_MSG = "I can’t help with that. Please try a safer or different request."
  
class LowTempModelConfig(ModelConfig):
    """
    A custom model configuration that sets zero temp on ModelConfig.
    """
    TEMPERATURE = 0  # Override the temperature value

class LoggerConfig:
  """
      Configuration settings for application logging.

      Attributes:
          LOG_NAME_INFO (str): Name of the info logger.
          LOG_NAME_ERROR (str): Name of the error logger.
          LOG_FILE_INFO (str): Path to the info log file.
          LOG_FILE_ERROR (str): Path to the error log file.

  """
  LOG_NAME_INFO = "chatbot-info"
  LOG_NAME_ERROR = "chatbot-error"

  LOG_FILE_INFO = 'chatbot_info.log'
  LOG_FILE_ERROR = "chat_errors.log"
