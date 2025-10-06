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

        INPUT_USD_PER_1K (float): Cost per 1k input tokens in USD.
        OUTPUT_USD_PER_1K (float): Cost per 1k output tokens in USD.
        TOKENS_PER_MESSAGE (int): Fixed overhead tokens per message.
        TOKENS_PER_NAME (int): Extra token cost if `name` field is used.
        REPLY_LEADING (int): Overhead tokens for assistant reply start.
    """

    MODEL = "gpt-4o-mini"
    MODEL_PROVIDER = "openai"
    OPTION = "VANILLA"  # VANILLA OR LANGCHAIN
    EMBEDDING_MODEL = "text-embedding-3-large"

    # Model specific info
    TEMPERATURE = 0.7
    TOP_P = 1.0
    MAX_TOKENS = 1000

    # Pricing information
    INPUT_USD_PER_1K = 0.15
    OUTPUT_USD_PER_1K = 0.60

    # Token overhead estimates
    TOKENS_PER_MESSAGE = 4
    TOKENS_PER_NAME = 1
    REPLY_LEADING = 3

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

    LOG_FILE_INFO = "chatbot_info.log"
    LOG_FILE_ERROR = "chat_errors.log"


class EmbeddingConfig:
    """
    Configuration for embedding model.
    """

    MODEL = "text-embedding-3-large"
    PROVIDER = "openai"


class NERConfig:
    """
    Configuration settings for Named Entity Recognition (NER).

    Attributes:
        MODEL_NAME (str): The name of the NER model to use.
        CACHE_DIR (str): Directory to cache the model files.
    """

    MODEL_NAME = "dslim/distilbert-NER"
    CACHE_DIR = "./ner_model_cache"


class RetrievalConfig:
    # How many results to fetch per retriever before merging
    OVERFETCH_MULTIPLIER = 3

    # Weighting for ensemble scoring
    COSINE_WEIGHT = 0.7
    EXACT_WEIGHT = 0.3

    # Threshold to decide when retrieval is low-confidence
    LOW_CONF_THRESHOLD = 0.35

    # Max number of rewrites before giving up
    MAX_REWRITES = 3

    # Reranker params
    RERANK_OVERFETCH_MULTIPLIER = 2
    RERANK_MAX_OUTPUT_TOKENS = 2000

    # Rewrite params
    REWRITE_TEMPERATURE = 0.3
    REWRITE_MAX_OUTPUT_TOKENS = 50

class RagevalConfig:
    OUTPUT_PATH = "scripts/RAG_eval/insurance_eval.json"
    EVAL_MODEL = "gpt-4o-mini"
    TOP_K = 5
    THRESHOLDS = {
        "faithfulness": 0.70,
        "context_precision": 0.70,
        "context_recall": 0.70,
        "context_relevancy": 0.70,
        "answer_relevancy": 0.70,
    }