from config.paths import DATA_CLAIMS_DIR, NER_MODEL_CACHE_DIR, OUT_POLICIES_DIR, RAG_EVAL_OUTPUT 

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
    CACHE_DIR = str(NER_MODEL_CACHE_DIR)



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
    OUTPUT_PATH = str(RAG_EVAL_OUTPUT)
    EVAL_MODEL = "gpt-4o-mini"
    TOP_K = 5
    THRESHOLDS = {
        "faithfulness": 0.70,
        "context_precision": 0.70,
        "context_recall": 0.70,
        "context_relevancy": 0.70,
        "answer_relevancy": 0.70,
    }

class TravelAgentConfig:
    """
    Configuration settings for the travel policy agent.

    Attributes:
        STRICT_LLM_TEMPERATURE (float): Temperature for strict LLM tasks.
        QUESTION_LLM_TEMPERATURE (float): Temperature for question generation.
        TRAVEL_POLICY_AGENT_WELCOME_MESSAGE (str): Welcome message for the agent.
        CORRECTION_EXTRACTION_RULES (str): Business rules for correction extraction.
        CURRENCY (str): Currency symbol for quotes.
        POLICY_KB_TEXT (str): Knowledge base text for policy details and add-ons.
        MARGIN (int): PDF margin size.
        LINE_H (int): PDF line height.
        HEADER_GAP (int): PDF header gap.
        SECTION_GAP (int): PDF section gap.
        FOOTER_Y (int): PDF footer position.
        OUT_DIR (str): Output directory for generated policies.
        FONT (str): Default font for PDF.
        FONT_BOLD (str): Bold font for PDF.
        DISCLAIMER (str): Disclaimer text for policy quotes.
    """
    STRICT_LLM_TEMPERATURE = 0
    QUESTION_LLM_TEMPERATURE = 0.7
    TRAVEL_POLICY_AGENT_WELCOME_MESSAGE = "Hi! I’m your Travel Policy assistant. I’ll ask a short series of questions to prepare your travel insurance quote. If you need a human or want to switch to our general assistant, just say so at any time. Let's get started!"
    CORRECTION_EXTRACTION_RULES = (
        "- Trip type decides required date fields:\n"
        "  • Single Trip → need start_date and end_date (duration ≤ 90 days)\n"
        "  • Annual → need max_days_per_trip ∈ {15, 30, 45}\n"
        "- destination_region ∈ {Domestic, EU, Worldwide}\n"
        "- traveller_ages are integers\n"
        "- add_on_* are booleans (yes/no)\n"
        "- contact_email looks like an email; contact_phone is a phone string\n"
        "- For date_iso use strict 'YYYY-MM-DD'\n"
        "- If the user mentions no valid changes, return an empty items list\n"
        "- IMPORTANT: Use field keys EXACTLY as provided in 'Allowed fields (keys)'"
    )
    CURRENCY = "$"
    POLICY_KB_TEXT = """
        GDPR: We collect only what’s needed to issue a quote/policy.
        Trip Types:
        - Single trip: one trip only. Duration = Start→End, max 90 days.
        - Annual multi-trip: many trips within 12 months. Each trip has a max duration cap (15/30/45 days).
        Regions:
        - Domestic: travel within your home country only
        - EU: travel within the European Union (including Domestic)
        - Worldwide: travel anywhere (including EU & Domestic)
        Add-ons:
        - Extreme sports:cost +60$. Covers the next sports: bungee jumping, skydiving, scuba diving, rock climbing, paragliding, white-water rafting.
        - Cancellation:cost +60$. Covers trip cancellation for covered reasons (e.g., illness/injury/serious family event); proof needed.
        - Baggage:cost +40$. Covers baggage loss, theft, damage, or delay (within limits/exclusions).
    """
    MARGIN      = 50
    LINE_H      = 20
    HEADER_GAP  = 50
    SECTION_GAP = 25
    FOOTER_Y    = 14
    
    OUT_DIR = str(OUT_POLICIES_DIR)
    CLAIMS_DIR = str(DATA_CLAIMS_DIR)
    FONT = "Helvetica"
    FONT_BOLD = "Helvetica-Bold"
    DISCLAIMER = "Indicative, non-binding. Final premium subject to underwriting and terms."    