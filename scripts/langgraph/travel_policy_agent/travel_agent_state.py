from typing import Optional, TypedDict, Annotated

from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage

class TravelQAState(TypedDict, total=False):
    """
    Represents the state of the travel policy agent during the intake workflow.

    Stores all relevant data, workflow progress, user messages, and metadata needed
    for policy quoting, review, handoff, and escalation.

    Fields:
        data: Dictionary with collected user inputs for the policy.
        ask_order: List of fields to collect in order.
        field_specs: List of field specification dictionaries.
        pending_field: The field currently awaiting user input.
        messages: List of conversation messages (user and assistant).
        review_step: Current review step identifier.
        review_status: Status of the review process.
        quote_step: Current quote step identifier.
        quote: Dictionary with quote details.
        issue_status: Status of policy issuance.
        handoff: Dictionary with handoff metadata.
        escalation: Dictionary with escalation metadata.
        persona: The persona type for the agent (e.g., policyholder, broker).
        question_text: The current question text presented to the user.
        next_after_answer: The next node to execute after user answer.
        awaiting: Awaiting status for confirmation or escalation.
        resume_to: Node to resume to after interruption.
        policy_pdf_path: Path to the generated policy PDF document.
        rows_text: Text representation of data rows for review.
    """
    data: dict
    ask_order: list[str]
    field_specs: list[dict]
    pending_field: str | None 

    messages: Annotated[list[AnyMessage], add_messages]

    review_step: str            
    review_status: str              
    quote_step: str               
    quote: dict                  
    issue_status: str            

    handoff: dict
    escalation: dict
    thread_id: Optional[str]
    persona: str
    question_text: str         
    next_after_answer: str | None
    awaiting: str | None
    resume_to: str | None
    policy_pdf_path: Optional[str]
    rows_text: Optional[str]
    
initial_state: TravelQAState = {
    "data": {},
    "ask_order": [
        "gdpr_consent","contact_name","contact_email","contact_phone",
        "trip_type","start_date","end_date","max_days_per_trip",
        "destination_region","traveller_ages",
        "add_on_extreme_sports","add_on_cancellation","add_on_baggage"
    ],
    "field_specs": [
        {"field":"gdpr_consent","type":"boolean","question_seed":"Do you consent to personal data processing (GDPR)?"},
        {"field":"contact_name","type":"string","question_seed":"What is your full name?"},
        {"field":"contact_email","type":"string","question_seed":"What is your email address?"},
        {"field":"contact_phone","type":"phone","question_seed":"What is your phone number (with country code)?"},
        {"field":"trip_type","type":"enum","options":["Single","Annual"],"question_seed":"Which trip type do you need: Single or Annual?"},
        {"field":"start_date","type":"date_iso","question_seed":"What is the trip start date?","applies_when":{"trip_type":"Single"}},
        {"field":"end_date","type":"date_iso","question_seed":"What is the trip end date?","applies_when":{"trip_type":"Single"}},
        {"field":"max_days_per_trip","type":"enum","options":[15,30,45],"question_seed":"For annual cover, max days per trip (15/30/45)?","applies_when":{"trip_type":"Annual"}},
        {"field":"destination_region","type":"enum","options":["Domestic","EU","Worldwide"],"question_seed":"Destination region: Domestic, EU, or Worldwide?"},
        {"field":"traveller_ages","type":"list[int]","question_seed":"Traveller ages?"},
        {"field":"add_on_extreme_sports","type":"boolean","question_seed":"Do you want to add extreme sports cover to your policy?"},
        {"field":"add_on_cancellation","type":"boolean","question_seed":"Do you want to add trip cancellation cover to your policy?"},
        {"field":"add_on_baggage","type":"boolean","question_seed":"Do you want to add baggage cover to your policy?"},
        {"field":"broker_name","type":"string","question_seed":"What is the broker's full name?"},
        {"field":"broker_email","type":"string","question_seed":"What is the broker's email address?"},
    ],
    "trace": {},
    "messages": [],
    "pending_field": None,
    "policy_pdf_path": "",
    "thread_id": None
}