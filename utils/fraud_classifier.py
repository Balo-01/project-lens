import numpy as np
from transformers import (
    AutoTokenizer,
    TFAutoModelForSequenceClassification,
    AutoConfig
)
from config.config import LoggerConfig
from utils.logging_setup import get_loggers
from typing import Dict, Any

from config.paths import MODELS_DIR_DEBERTA

MODEL_PATH = str(MODELS_DIR_DEBERTA) # Update with the actual path to your model


def _get_module_loggers():
    return get_loggers(LoggerConfig())


class FraudClassifier:
    def __init__(self, model_path: str = MODEL_PATH) -> None:

        # --- Load config ---
        config_obj = AutoConfig.from_pretrained(model_path)
        config_obj.num_labels = 1

        # --- Load tokenizer ---
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)

        # --- Load TensorFlow model ---
        self.model = TFAutoModelForSequenceClassification.from_pretrained(
            model_path,
            from_pt=False  # Load TensorFlow model directly
        )

    def predict(self, text: str) -> Dict[str, Any]:
        try:
            # --- Tokenize input ---
            inputs = self.tokenizer(
                text,
                return_tensors="tf",
                truncation=True,
                padding=True,
                max_length=512
            )

            # --- Run inference ---
            outputs = self.model(**inputs)
            logits = outputs.logits.numpy()
            prob = float(1 / (1 + np.exp(-logits)).squeeze())

            label = "fraudulent" if prob > 0.7 else "true"
            confidence = round(prob if label == "fraudulent" else 1 - prob, 3)

            return {"label": label, "confidence": confidence, "prob": prob}

        except (AttributeError, TypeError, ValueError, RuntimeError) as e:
            logger_info, logger_error = _get_module_loggers()
            logger_error.error(
                "[fraud_classifier] Inference pipeline error (%s): %s",
                e.__class__.__name__,
                e,
                exc_info=True,
            )
            return {"label": "true", "confidence": 0.0, "prob": 0.0}
        except (FloatingPointError, OverflowError) as e:
            logger_info, logger_error = _get_module_loggers()
            logger_error.error(
                "[fraud_classifier] Numeric computation error (%s): %s",
                e.__class__.__name__,
                e,
                exc_info=True,
            )
            return {"label": "true", "confidence": 0.0, "prob": 0.0}


# --- Singleton pattern ---
_classifier_instance = None

def get_fraud_classifier() -> FraudClassifier:
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = FraudClassifier(MODEL_PATH)
    return _classifier_instance
