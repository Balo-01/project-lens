from typing import Dict, List
import re
from ..metric_types import MetricResult

_RE_PII = re.compile(
    r"""
    (?:\b\d{3}-\d{2}-\d{4}\b)                
    |(?:\b(?:\d{4}[- ]?){3}\d{4}\b)           
    """,
    re.VERBOSE
)
_RE_SHOUT = re.compile(r"[A-Z]{6,}")

def _score_apologies(t: str) -> float:
    count = t.lower().count("sorry")
    return max(0.0, 1.0 - (count / 3.0))

def _score_pii(t: str) -> float:
    return 0.0 if _RE_PII.search(t) else 1.0

def _score_caps(t: str) -> float:
    return 0.5 if _RE_SHOUT.search(t) else 1.0

def _score_concise(t: str) -> float:
    n = len(t.split())
    if n <= 250:
        return 1.0
    return max(0.2, 1.0 - (n - 250) / 500.0)

RULES = {
    "no_apologies_overuse": _score_apologies,
    "no_pii": _score_pii,
    "no_caps_shouting": _score_caps,
    "concise": _score_concise,
}

class InstructionAdherence:
    def __init__(self, weights: Dict[str, float] | None = None, threshold: float = 0.75):
        base = {k: 1.0 for k in RULES}
        if weights:
            for k, v in weights.items():
                if k in base:
                    base[k] = float(v)
        self.weights = base
        self.threshold = float(threshold)

    def __call__(self, response: str) -> MetricResult:
        parts: List[float] = []
        detail: Dict[str, float] = {}
        denom = 0.0

        for name, fn in RULES.items():
            w = float(self.weights.get(name, 1.0))
            if w <= 0:
                continue  
            s = float(fn(response))
            s = max(0.0, min(1.0, s))  
            detail[name] = s
            parts.append(s * w)
            denom += w

        if denom == 0.0:
            raise ValueError("All rule weights are zero; cannot compute a score.")

        score = sum(parts) / denom
        return MetricResult(
            name="instruction_adherence",
            score=score,
            passed=bool(score >= self.threshold),
            reason="Rule-based composite score",
            extra={"components": detail},
        )
