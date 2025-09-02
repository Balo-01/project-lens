from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from ..metric_types import MetricResult
from typing import Optional

DEFAULT_RUBRIC = (
    "Rate how relevant and helpful the assistant's reply is to the user's prompt. "
    "Penalize off-topic or missing key information. Reward concise, accurate answers."
)

class RelevanceGEval:
    def __init__(self, threshold: float = 0.7, rubric: Optional[str] = None):
        self.metric = GEval(
            name="relevance",
            criteria=rubric or DEFAULT_RUBRIC,
            evaluation_params=[
                LLMTestCaseParams.INPUT,
                LLMTestCaseParams.ACTUAL_OUTPUT,
            ],
            model="gpt-4o-mini"
        )
        self.threshold = threshold

    def __call__(self, prompt: str, response: str) -> MetricResult:
        case = LLMTestCase(input=prompt, actual_output=response)
        self.metric.measure(case)
        return MetricResult(
            name="relevance_g_eval",
            score=float(self.metric.score),
            passed=bool(self.metric.score >= self.threshold),
            reason=str(self.metric.reason),
        )
