from typing import Optional
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from ..metric_types import MetricResult


DEFAULT_RUBRIC = (
"Rate the response on coherence and fluency: logical flow, clarity, "
"grammar, and readability. Penalize contradictions, rambling, or broken grammar."
)

class CoherenceGEval:
    def __init__(self, threshold: float = 0.7, rubric: Optional[str] = None):
        self.metric = GEval(
            name = "coherence",
            criteria = rubric or DEFAULT_RUBRIC,
            evaluation_params=[
                LLMTestCaseParams.INPUT,
                LLMTestCaseParams.ACTUAL_OUTPUT,
            ],
            model="gpt-4o-mini"
        )
        self.threshold = threshold
        
    def __call__(self, prompt: str, response: str) -> MetricResult:
        case = LLMTestCase(
            input=prompt,
            actual_output=response
        )
        self.metric.measure(case)
        return MetricResult(
            name="coherence_g_eval",
            score=float(self.metric.score),
            passed=bool(self.metric.score >= self.threshold),
            reason=str(self.metric.reason)
        )
    