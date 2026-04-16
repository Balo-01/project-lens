from __future__ import annotations

from config.config import ModelConfig
from typing import Optional

from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams

DEFAULT_MODEL = ModelConfig.MODEL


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


def evaluate_geval_metric(
    *,
    name: str,
    prompt: str,
    response: str,
    criteria: str,
    threshold: float,
    model: str = DEFAULT_MODEL,
) -> dict:
    metric = GEval(
        name=name,
        criteria=criteria,
        evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
        model=model,
    )

    case = LLMTestCase(
        input=prompt,
        actual_output=response,
    )
    metric.measure(case)

    score = float(metric.score or 0.0)

    return _mk_result(
        name,
        score,
        score >= threshold,
        str(metric.reason or ""),
        {
            "threshold": threshold,
            "rubric_used": criteria,
            "model": model,
        },
    )