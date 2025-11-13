from typing import Annotated, List, Optional, Literal, Dict, Any

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages
from pydantic import BaseModel, Field


class RouterState(BaseModel):
    messages: Annotated[List[BaseMessage], add_messages] = Field(default_factory=list)
    persona: List[str] = Field(default_factory=list)
    context_chunks: List[Dict[str, Any]] = Field(default_factory=list)

    def __getitem__(self, item):
        return getattr(self, item)

    def __setitem__(self, item, value):
        return setattr(self, item, value)

    def get(self, item, default=None):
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
    destination: Optional[Literal["Domestic", "EU", "Worldwide"]] = None
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    client_name: Optional[str] = None
    client_email: Optional[str] = None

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
    cancel_requested: bool = False
    retry: bool = False

    def __getitem__(self, item):
        return getattr(self, item)

    def __setitem__(self, item, value):
        return setattr(self, item, value)

    def get(self, item, default=None):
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
    cancel_requested: bool = False
    retry: bool = False

    def __getitem__(self, item):
        return getattr(self, item)

    def __setitem__(self, item, value):
        return setattr(self, item, value)

    def get(self, item, default=None):
        return getattr(self, item, default)
