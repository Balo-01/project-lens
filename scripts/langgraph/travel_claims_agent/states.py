from typing import Annotated, List, Optional, Literal, Dict, Any

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages
from pydantic import BaseModel, Field, field_validator


class RouterState(BaseModel):
    messages: Annotated[List[BaseMessage], add_messages] = Field(default_factory=list)
    persona: List[str] = Field(default_factory=list)
    context_chunks: List[Dict[str, Any]] = Field(default_factory=list)

    def __getitem__(self, item) -> Any:
        return getattr(self, item)

    def __setitem__(self, item, value) -> None:
        return setattr(self, item, value)

    def get(self, item, default=None) -> Any:
        return getattr(self, item, default)

class FNOLFields(BaseModel):
    policy_id: Optional[str] = None
    loss_type: Optional[Literal[
        "medical_expense",
        "trip_cancellation",
        "baggage_loss",
        "travel_delay",
        "theft",
        "trip_interruption"
    ]] = None
    loss_date: Optional[str] = None
    description: Optional[str] = None
    destination: Optional[Literal["Domestic", "Eu", "Worldwide"]] = None
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    client_name: Optional[str] = None
    client_email: Optional[str] = None

    @field_validator("loss_type", mode="before")
    def validate_loss_type(cls, v) -> Optional[str]:
        if not v:
            return None
        v = v.strip().lower()

        match True:
            case _ if v.startswith("medical"):
                return "medical_expense"
            case _ if "cancel" in v:
                return "trip_cancellation"
            case _ if v.startswith("baggage"):
                return "baggage_loss"
            case _ if v.startswith("travel"):
                return "travel_delay"
            case _ if "theft" in v or "stolen" in v:
                return "theft"
            case _ if "interrupt" in v:
                return "trip_interruption"
            case _:
                return None

    @field_validator("destination", mode="before")
    def validate_destination(cls, v) -> Optional[str]:
        if not v:
            return None
        v = v.strip().lower().capitalize()
        if v in ["Domestic", "Eu", "Worldwide"]:
            return v
        return None

class FNOLSubgraphState(BaseModel):
    messages: Annotated[List[BaseMessage], add_messages] = Field(default_factory=list)
    persona: List[str] = Field(default_factory=list)
    extraction_window: int = 0
    context_chunks: List[Dict[str, Any]] = Field(default_factory=list)
    fnol_data: FNOLFields = Field(default_factory=FNOLFields)
    submission_ready: bool = False
    policy_valid: bool = False
    fraud_flag: bool = False
    clarification_needed: bool = False
    claim_id: str = ""
    interaction_validity: str = ""
    confidence: float = 0.0
    raw_per_turn: Optional[List[float]] = Field(default_factory=list)
    routing_decision: Optional[str] = ""
    cancel_requested: bool = False
    retry: bool = False

    def __getitem__(self, item) -> Any:
        return getattr(self, item)

    def __setitem__(self, item, value) -> None:
        return setattr(self, item, value)

    def get(self, item, default=None) -> Any:
        return getattr(self, item, default)


class StatusFields(BaseModel):
    claim_id: Optional[str] = None
    contact_email: Optional[str] = None


class StatusSubgraphState(BaseModel):
    messages: Annotated[List[BaseMessage], add_messages] = Field(default_factory=list)
    persona: List[str] = Field(default_factory=list)
    extraction_window: int = 0
    context_chunks: List[Dict[str, Any]] = Field(default_factory=list)
    status_data: StatusFields = Field(default_factory=StatusFields)
    submission_ready: bool = False
    claim_verified: bool = False
    user_verified: bool = False
    fraud_flag: bool = False
    clarification_needed: bool = False
    interaction_validity: str = ""
    confidence: float = 0.0
    raw_per_turn: Optional[List[float]] = Field(default_factory=list)
    routing_decision: Optional[str] = ""
    cancel_requested: bool = False
    retry: bool = False

    def __getitem__(self, item) -> Any:
        return getattr(self, item)

    def __setitem__(self, item, value) -> None:
        return setattr(self, item, value)

    def get(self, item, default=None) -> Any:
        return getattr(self, item, default)
