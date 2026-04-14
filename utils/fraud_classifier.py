import numpy as np
from transformers import (
    AutoTokenizer,
    TFAutoModelForSequenceClassification,
    AutoConfig
)

from config.paths import MODELS_DIR_DEBERTA

MODEL_PATH = str(MODELS_DIR_DEBERTA) # Update with the actual path to your model


class FraudClassifier:
    def __init__(self, model_path: str = MODEL_PATH):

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

    def predict(self, text: str):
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

        except Exception as e:
            return {"label": "true", "confidence": 0.0, "prob": 0.0}


# --- Singleton pattern ---
_classifier_instance = None

def get_fraud_classifier():
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = FraudClassifier(MODEL_PATH)
    return _classifier_instance
