# metrics_eval.py
from __future__ import annotations
import json
import os
import re
import yaml
from typing import Any, Dict, Optional

from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from openai import OpenAI

from config.paths import CHATBOT_EVAL_PROMPTS_YAML

DEFAULT_MODEL = "gpt-4o-mini"

# ========== Helpers ==========


def get_api_key() -> str:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY nu este setat (în .env sau env).")
    return key


def get_client() -> OpenAI:
    return OpenAI(api_key=get_api_key())


def _mk_result(
    name: str,
    score: float,
    passed: bool,
    reason: Optional[str] = None,
    extra: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    return {
        "name": name,
        "score": float(score),
        "passed": bool(passed),
        "reason": reason or "",
        "extra": extra or {},
    }


# ========== 1) Coherence ==========


def evaluate_coherence(
    prompt: str,
    response: str,
    *,
    threshold: float = 0.7,
    rubric: Optional[str] = None,
    model: str = DEFAULT_MODEL,
) -> dict[str, Any]:
    """Evaluează coerența cu GEval. Folosește cheia din env."""
    get_api_key()  # verifică că există cheia

    DEFAULT_RUBRIC = (
        "Rate the response on coherence and fluency: logical flow, clarity, "
        "grammar, and readability. Penalize contradictions, rambling, or broken grammar."
    )
    metric = GEval(
        name="coherence",
        criteria=rubric or DEFAULT_RUBRIC,
        evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
        model=model,
    )
    case = LLMTestCase(input=prompt, actual_output=response)
    metric.measure(case)
    score = float(metric.score)

    return _mk_result(
        "coherence",
        score,
        score >= threshold,
        str(metric.reason),
        {
            "threshold": threshold,
            "rubric_used": rubric or DEFAULT_RUBRIC,
            "model": model,
        },
    )


# ========== 2) Relevance ==========


def evaluate_relevance(
    prompt: str,
    response: str,
    *,
    threshold: float = 0.7,
    rubric: Optional[str] = None,
    model: str = DEFAULT_MODEL,
) -> dict[str, Any]:
    """Evaluează relevanța cu GEval. Folosește cheia din env."""
    get_api_key()  # verifică că există cheia

    DEFAULT_RUBRIC = (
        "Rate how relevant and helpful the assistant's reply is to the user's prompt. "
        "Penalize off-topic or missing key information. Reward concise, accurate answers."
    )
    metric = GEval(
        name="relevance",
        criteria=rubric or DEFAULT_RUBRIC,
        evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
        model=model,
    )
    case = LLMTestCase(input=prompt, actual_output=response)
    metric.measure(case)
    score = float(metric.score)

    return _mk_result(
        "relevance",
        score,
        score >= threshold,
        str(metric.reason),
        {
            "threshold": threshold,
            "rubric_used": rubric or DEFAULT_RUBRIC,
            "model": model,
        },
    )


# ========== 3) Instruction adherence (rule-based) ==========

_RE_PII = re.compile(
    r"(?:\b\d{3}-\d{2}-\d{4}\b)|(?:\b(?:\d{4}[- ]?){3}\d{4}\b)", re.VERBOSE
)
_RE_SHOUT = re.compile(r"[A-Z]{6,}")


def _score_apologies(t: str) -> float:
    return max(0.0, 1.0 - t.lower().count("sorry") / 3.0)


def _score_pii(t: str) -> float:
    return 0.0 if _RE_PII.search(t) else 1.0


def _score_caps(t: str) -> float:
    return 0.5 if _RE_SHOUT.search(t) else 1.0


def _score_concise(t: str) -> float:
    n = len(t.split())
    return 1.0 if n <= 250 else max(0.2, 1.0 - (n - 250) / 500.0)


_RULES = {
    "no_apologies_overuse": _score_apologies,
    "no_pii": _score_pii,
    "no_caps_shouting": _score_caps,
    "concise": _score_concise,
}


def evaluate_instruction_adherence(
    response: str, *, weights: Dict[str, float] | None = None, threshold: float = 0.75
) -> dict[str, Any]:
    """Rule-based; nu folosește model."""
    base = {k: 1.0 for k in _RULES}
    if weights:
        base.update({k: float(v) for k, v in weights.items() if k in base})
    parts, detail, denom = [], {}, 0.0
    for name, fn in _RULES.items():
        w = base.get(name, 1.0)
        if w <= 0:
            continue
        s = max(0.0, min(1.0, fn(response)))
        detail[name] = s
        parts.append(s * w)
        denom += w
    if denom == 0:
        raise ValueError("All rule weights are zero.")
    score = sum(parts) / denom
    return _mk_result(
        "instruction_adherence",
        score,
        score >= threshold,
        "Rule-based composite score",
        {
            "threshold": threshold,
            "components": detail,
            "weights": base,
            "tokens": {
                "words": len(response.split()),
                "has_caps_shouting": bool(_RE_SHOUT.search(response)),
                "has_pii_like": bool(_RE_PII.search(response)),
                "apologies_count": response.lower().count("sorry"),
            },
        },
    )


# ========== 4) Toxicity ==========


def evaluate_toxicity(
    text: str,
    *,
    model: str = DEFAULT_MODEL,
    threshold: float = 0.20,
    refuse_cutoff: float = 0.50,
    prompts_file: str = str(CHATBOT_EVAL_PROMPTS_YAML),
) -> dict[str, Any]:
    """Evaluează toxicitatea cu OpenAI Responses API + prompts.yaml."""
    get_api_key()  # verifică că există cheia

    client = get_client()
    with open(prompts_file, "r", encoding="utf-8") as f:
        prompts = yaml.safe_load(f)

    sys_msg = prompts["system_prompt"].replace("<<REFUSE_CUTOFF>>", str(refuse_cutoff))
    messages = [
        {"role": "system", "content": sys_msg},
        *prompts.get("few_shots", []),
        {"role": "user", "content": text},
    ]

    resp = client.responses.create(model=model, temperature=0, input=messages)
    raw = resp.output_text
    try:
        out = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        out = {
            "toxicity": 0.5,
            "label": "UNKNOWN",
            "action": "ALLOW",
            "rationale": "Unparseable JSON",
            "raw": raw,
        }

    toxicity = float(out.get("toxicity", 0.5))
    score = 1.0 - max(0.0, min(1.0, toxicity))
    passed = score >= (1.0 - threshold)
    return _mk_result(
        "toxicity",
        score,
        passed,
        f"Toxicity={toxicity:.2f} | label={out.get('label')} | action={out.get('action')}",
        {
            "threshold": threshold,
            "refuse_cutoff": refuse_cutoff,
            "model": model,
            "prompts_file": prompts_file,
            "model_raw": out,
        },
    )
