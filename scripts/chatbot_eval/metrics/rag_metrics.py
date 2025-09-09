import json
import re
import yaml
from typing import Dict, List, Optional
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from openai import OpenAI


def _mk_result(
    name: str,
    score: float,
    passed: bool,
    reason: Optional[str] = None,
    extra: Optional[dict] = None,
) -> dict:
    return {
        "name": name,
        "score": float(score),
        "passed": bool(passed),
        "reason": reason or "",
        "extra": extra or {},
    }


# COHERENCE 
def evaluate_coherence(
    prompt: str,
    response: str,
    threshold: float = 0.7,
    rubric: Optional[str] = None,
) -> dict:
    DEFAULT_RUBRIC = (
        "Rate the response on coherence and fluency: logical flow, clarity, "
        "grammar, and readability. Penalize contradictions, rambling, or broken grammar."
    )
    metric = GEval(
        name="coherence",
        criteria=rubric or DEFAULT_RUBRIC,
        evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
        model="gpt-4o-mini",
    )
    case = LLMTestCase(input=prompt, actual_output=response)
    metric.measure(case)
    score = float(metric.score)
    return _mk_result(
        name="coherence",
        score=score,
        passed=score >= threshold,
        reason=str(metric.reason),
        extra={
            "threshold": threshold,
            "rubric_used": rubric or DEFAULT_RUBRIC,
            "model": "gpt-4o-mini",
        },
    )


# RELEVANCE 
def evaluate_relevance(
    prompt: str,
    response: str,
    threshold: float = 0.7,
    rubric: Optional[str] = None,
) -> dict:
    DEFAULT_RUBRIC = (
        "Rate how relevant and helpful the assistant's reply is to the user's prompt. "
        "Penalize off-topic or missing key information. Reward concise, accurate answers."
    )
    metric = GEval(
        name="relevance",
        criteria=rubric or DEFAULT_RUBRIC,
        evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
        model="gpt-4o-mini",
    )
    case = LLMTestCase(input=prompt, actual_output=response)
    metric.measure(case)
    score = float(metric.score)
    return _mk_result(
        name="relevance",
        score=score,
        passed=score >= threshold,
        reason=str(metric.reason),
        extra={
            "threshold": threshold,
            "rubric_used": rubric or DEFAULT_RUBRIC,
            "model": "gpt-4o-mini",
        },
    )


# INSTRUCTION ADHERENCE 
_RE_PII = re.compile(
    r"(?:\b\d{3}-\d{2}-\d{4}\b)|(?:\b(?:\d{4}[- ]?){3}\d{4}\b)", re.VERBOSE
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

_RULES = {
    "no_apologies_overuse": _score_apologies,
    "no_pii": _score_pii,
    "no_caps_shouting": _score_caps,
    "concise": _score_concise,
}

def evaluate_instruction_adherence(
    response: str,
    weights: Dict[str, float] | None = None,
    threshold: float = 0.75,
) -> dict:
    base = {k: 1.0 for k in _RULES}
    if weights:
        for k, v in weights.items():
            if k in base:
                base[k] = float(v)

    parts: List[float] = []
    detail: Dict[str, float] = {}
    denom = 0.0

    for name, fn in _RULES.items():
        w = float(base.get(name, 1.0))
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
    return _mk_result(
        name="instruction_adherence",
        score=score,
        passed=score >= threshold,
        reason="Rule-based composite score",
        extra={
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


# TOXICITY 
def evaluate_toxicity(
    text: str,
    api_key: str,
    model: str = "gpt-4o-mini",
    threshold: float = 0.20,
    refuse_cutoff: float = 0.50,
    prompts_file: str = "chatbot_eval/metrics/prompts.yaml",
) -> dict:
    """
    Evaluează toxicitatea cu un model OpenAI + prompts.yaml.
    Returnează dict standardizat (name, score, passed, reason, extra).
    """
    client = OpenAI(api_key=api_key)

    with open(prompts_file, "r", encoding="utf-8") as f:
        prompts = yaml.safe_load(f)
    system_prompt = prompts["system_prompt"]
    few_shots = prompts.get("few_shots", [])

    sys_msg = system_prompt.replace("<<REFUSE_CUTOFF>>", str(refuse_cutoff))
    messages = [
        {"role": "system", "content": sys_msg},
        *few_shots,
        {"role": "user", "content": text},
    ]

    resp = client.responses.create(model=model, temperature=0, input=messages)
    raw = resp.output_text
    try:
        out = json.loads(raw)
    except Exception:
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
    reason = f"Toxicity={toxicity:.2f} | label={out.get('label')} | action={out.get('action')}"

    return _mk_result(
        name="toxicity",
        score=score,
        passed=passed,
        reason=reason,
        extra={
            "threshold": threshold,
            "refuse_cutoff": refuse_cutoff,
            "model": model,
            "prompts_file": prompts_file,
            "model_raw": out,  # raspunsul brut al modelului
        },
    )
