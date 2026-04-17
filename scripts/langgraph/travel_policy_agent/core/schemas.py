from typing import List, Literal, Optional, Union

from pydantic import BaseModel, Field


class QuestionResponse(BaseModel):
    question_text: str


class ConfirmationLabel(BaseModel):
    label: Literal["affirmative", "negative", "ambiguous"]


class IntentLabel(BaseModel):
    intent: Literal["continue", "handoff_general", "escalate_human"]


class TopicLabel(BaseModel):
    label: Literal["travel_policy", "policy_faq", "other_insurance", "non_insurance"]


class ExtractionResponse(BaseModel):
    value: Optional[Union[str, bool, List[int], None]]


class Correction(BaseModel):
    field: str
    new_value: Optional[Union[str, bool, int, List[int], List[str]]] = None


class CorrectionsPayload(BaseModel):
    items: List[Correction] = Field(default_factory=list)
