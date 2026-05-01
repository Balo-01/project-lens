from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"

DATA_DIR = PROJECT_ROOT / "data"
DOCUMENTS_DIR = PROJECT_ROOT / "documents"
LOGS_DIR = PROJECT_ROOT / "logs"
CONVERSATIONS_DIR = PROJECT_ROOT / "conversations"

MODELS_DIR_DEBERTA = PROJECT_ROOT / "models" / "deberta_v3_base_fraud_classifier"
MODELS_DIR_4TOPIC = PROJECT_ROOT / "models" / "model_4topic"
NER_MODEL_CACHE_DIR = PROJECT_ROOT / "ner_model_cache"

CONFIG_DIR = PROJECT_ROOT / "config"
CONFIG_GUARDRAILS_DIR = CONFIG_DIR / "config_guardrails"

OUT_POLICIES_DIR = PROJECT_ROOT / "out_policies"
DATA_CLAIMS_DIR = DATA_DIR / "claims"

POLICY_SOURCE_PDF = DATA_DIR / "projectlens_master_expanded.pdf"
POLICIES_CSV = DATA_DIR / "insurance_policies_modf.csv"

RAG_EVAL_DIR = PROJECT_ROOT / "scripts" / "RAG_eval"
RAG_EVAL_OUTPUT = RAG_EVAL_DIR / "insurance_eval.json"

CHATBOT_EVAL_DIR = PROJECT_ROOT / "scripts" / "chatbot_eval"
CHATBOT_EVAL_CASES_YAML = CHATBOT_EVAL_DIR / "examples" / "cases.yaml"
CHATBOT_EVAL_PROMPTS_YAML = CHATBOT_EVAL_DIR / "metrics" / "prompts.yaml"

CONVERSATION_TRACE_LOG = LOGS_DIR / "conversation_trace.jsonl"
FRAUD_DEBUG_LOG = LOGS_DIR / "fraud_debug_log.jsonl"
OPENAI_MONITOR_LOG = LOGS_DIR / "openai_monitor.log"

DEFAULT_TRUSTED_FUEL_PRICE_SOURCES_PATH = DATA_DIR / "fuel_price_sources" / "trusted_fuel_price_sources.json"
