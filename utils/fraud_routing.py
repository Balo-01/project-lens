import json
import os
from datetime import datetime
from typing import List, Dict, Any
from utils.fraud_classifier import get_fraud_classifier
from utils.log_safety import sanitize_log_value
from config.paths import CONVERSATION_TRACE_LOG
from utils.logging_setup import get_loggers
from config.config import LoggerConfig

THRESHOLD = 0.7
LOG_PATH = str(CONVERSATION_TRACE_LOG) # absolute path kept as str so the rest of the file behaves the same


def _get_module_loggers():
    return get_loggers(LoggerConfig())


def classify_conversation(conversation: List[Dict[str, str]]) -> Dict[str, Any]:
    """
    Classifies the entire conversation as 'true' or 'fraudulent'
    based on the global prediction of the DeBERTa classifier.

    Args:
        conversation: list of {"role": "user"|"assistant", "content": "..."} messages

    Returns:
        dict with:
            {
                "interaction_validity": "true" | "fraudulent",
                "confidence": float,
                "examples": [{"text": str, "score": float}]
            }
    """
    model = get_fraud_classifier()

    #  Combine all messages into a single conversation string
    conversation_text = " ".join(
        [
            msg["content"] if isinstance(msg, dict) and "content" in msg else str(msg)
            for msg in conversation
        ]
    )

    try:
        #  Run classifier on the full conversation at once
        result = model.predict(conversation_text)

        prob_fraud = (
            result["confidence"]
            if result["label"] == "fraudulent"
            else 1 - result["confidence"]
        )

        avg_score = prob_fraud
        label = "fraudulent" if avg_score >= THRESHOLD else "true"

        safe_excerpt = sanitize_log_value(conversation_text[:500])

        record = {
            "timestamp": datetime.utcnow().isoformat(),
            "interaction_validity": label,
            "confidence": round(float(avg_score), 4),
            "turns": len(conversation),
            "conversation_char_count": len(conversation_text),
            "examples": [{"text": safe_excerpt, "score": round(avg_score, 4)}],
        }

        #  Save audit log
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

        return record

    except (AttributeError, KeyError, TypeError, ValueError, RuntimeError) as e:
        logger_info, logger_error = _get_module_loggers()
        logger_error.error(
            "[fraud_routing] Failed to classify conversation (%s): %s",
            e.__class__.__name__,
            e,
            exc_info=True,
        )
        return {
            "interaction_validity": "true",
            "confidence": 0.0,
            "examples": [],
        }
    except (OSError, json.JSONDecodeError) as e:
        logger_info, logger_error = _get_module_loggers()
        logger_error.error(
            "[fraud_routing] Failed to persist fraud trace (%s): %s",
            e.__class__.__name__,
            e,
            exc_info=True,
        )
        return {
            "interaction_validity": "true",
            "confidence": 0.0,
            "examples": [],
        }
