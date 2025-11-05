from typing import Annotated, List, Optional, Literal

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages
from pydantic import BaseModel, Field


class RouterState(BaseModel):
    session_id: str = ""
    messages: Annotated[List[BaseMessage], add_messages] = Field(default_factory=list)
    persona: str = "policyholder"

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
    contact_info: Optional[str] = None
    client_contact: Optional[str] = None

class FNOLSubgraphState(BaseModel):
    session_id: str
    messages: Annotated[List[BaseMessage], add_messages] = Field(default_factory=list)
    persona: str = "policyholder"
    fnol_data: FNOLFields = Field(default_factory=FNOLFields)
    submission_ready: bool = False
    policy_valid: bool = False
    fraud_flag: bool = False
    claim_id: str = ""
    claim_pdf_path: str = ""
    interaction_validity: str = ""
    confidence: float = 0.0
    cancel_requested: bool = False

    def __getitem__(self, item):
        return getattr(self, item)

    def __setitem__(self, item, value):
        return setattr(self, item, value)

    def get(self, item, default=None):
        return getattr(self, item, default)


class StatusFields(BaseModel):
    claim_id: Optional[str] = None
    contact_info: Optional[str] = None


class StatusSubgraphState(BaseModel):
    session_id: str
    messages: Annotated[List[BaseMessage], add_messages] = Field(default_factory=list)
    persona: str = "policyholder"
    status_data: StatusFields = Field(default_factory=StatusFields)
    submission_ready: bool = False
    claim_verified: bool = False
    user_verified: bool = False
    fraud_flag: bool = False
    interaction_validity: str = ""
    confidence: float = 0.0
    cancel_requested: bool = False

    def __getitem__(self, item):
        return getattr(self, item)

    def __setitem__(self, item, value):
        return setattr(self, item, value)

    def get(self, item, default=None):
        return getattr(self, item, default)
