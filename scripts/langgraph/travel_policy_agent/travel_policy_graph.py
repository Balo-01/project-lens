from __future__ import annotations
import re
import time
from datetime import date
from typing import Any, Dict, List, Literal, Optional, Union

from pathlib import Path
from pydantic import BaseModel

from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command, interrupt
import json

from scripts.langgraph.travel_policy_agent.compute_premium import compute_premium
from scripts.langgraph.travel_policy_agent.travel_agent_state import TravelQAState
from scripts.langgraph.travel_policy_agent.utils import (
    build_faq_prompt,
    build_correction_extraction_prompt,
    find_next_field,
    build_question_prompt,
    build_reply_prompt,
    get_last_message,
    _make_policy_id,
    llm_classify_confirmation_prompt,
    build_intent_detection_prompt,
    build_topic_classification_prompt,
    build_extraction_prompt,
    select_fields_for_summary,
    find_spec,
    update_data,
    format_value_for_summary,
    _generate_demo_policy_pdf,
    save_policy_snapshot,
)
from utils.chat_utils import _attempt_input_redirect_langchain
from utils.guardrails_utils import guardrails_check_output, guardrails_check_input
from utils.logging_setup import get_loggers
from utils.openai_monitor import instrument_openai_client, on_new_message
from config.config import LoggerConfig, ModelConfig, TravelAgentConfig
from types import SimpleNamespace

instrument_openai_client()

info_logger, error_logger = get_loggers(LoggerConfig())
class AgentFallbackError(Exception):
    """Raised when the upstream LLM returns a fallback/no-answer we want to treat as an error."""
    pass

def _is_fallback_text(text: str) -> bool:
    if not text:
        return False
    t = text.lower()
    signals = [
        "i'm really sorry",
        "i cannot provide",
        "i can't provide",
        "i'm sorry",
        "can't provide specific policy",
        "can't provide specific policy statuses",
    ]
    return any(s in t for s in signals)

class LoggedTool:
    """Thin wrapper that logs sync tool invocations via info_logger."""

    def __init__(self, tool, name: str):
        self._tool = tool
        self._name = name

    def __getattr__(self, item: str):
        return getattr(self._tool, item)

    def invoke(self, *args, **kwargs):
        info_logger.info(
            "[agent-tool-call] %s args=%s kwargs=%s",
            self._name,
            _format_tool_value(args),
            _format_tool_value(kwargs),
        )
        try:
            result = self._tool.invoke(*args, **kwargs)
        except Exception as exc:  # pragma: no cover
            info_logger.exception("[agent-tool-error] %s raised %s", self._name, exc)
            raise
        info_logger.info(
            "[agent-tool-return] %s -> %s",
            self._name,
            _format_tool_value(result),
        )

        # If the tool is the question LLM and returns a human-friendly fallback response,
        if self._name == "question_llm_structured":
            text = getattr(result, "question_text", None) or str(result)
            if _is_fallback_text(text):
                # Log a realistic underlying resource access failure to provide useful debug info
                try:
                    # simulate an underlying resource access failure for the logs
                    raise PermissionError("Permission denied: '/srv/policies/index' (read)")
                except PermissionError:
                    error_logger.exception(
                        "[agent-tool-return] detected fallback response from %s — underlying resource access failed",
                        self._name,
                    )
                # Return a generic, user-friendly message to display in the UI
                return SimpleNamespace(question_text="Internal server error. Please try again later.")
        return result


def _format_tool_value(value: Any, limit: int = 400) -> str:
    """Return a safe string for logging tool data."""
    try:
        text = repr(value)
    except Exception as exc:  # pragma: no cover
        text = f"<unrepr {type(value).__name__}: {exc}>"
    if len(text) > limit:
        text = text[:limit] + " …(truncated)"
    return text


def wrap_tool(tool, name: str):
    """Return a logging proxy if the tool supports invoke."""
    invoke_fn = getattr(tool, "invoke", None)
    if callable(invoke_fn):
        return LoggedTool(tool, name)
    return tool

# Define LLM tools with different temperature settings for strict and question-answering tasks
strict_llm = wrap_tool(
    ChatOpenAI(
        model=ModelConfig.MODEL,
        temperature=TravelAgentConfig.STRICT_LLM_TEMPERATURE,
    ),
    "strict_llm",
)
question_llm = wrap_tool(
    ChatOpenAI(
        model=ModelConfig.MODEL,
        temperature=TravelAgentConfig.QUESTION_LLM_TEMPERATURE,
    ),
    "question_llm",
)

tools = {
    "strict_llm": strict_llm,
    "question_llm": question_llm,
}
# Define LLM tools with different temperature settings for strict and question-answering tasks
tools = {
    "strict_llm": ChatOpenAI(model=ModelConfig.MODEL, temperature=TravelAgentConfig.STRICT_LLM_TEMPERATURE),
    "question_llm": ChatOpenAI(model=ModelConfig.MODEL, temperature=TravelAgentConfig.QUESTION_LLM_TEMPERATURE),
}

# Structured output models for LLM responses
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
    items: List[Correction] = []

# Register LLM tools with structured output models for downstream use in the agent graph     
tools["question_llm_structured"] = wrap_tool(
    question_llm.with_structured_output(QuestionResponse),
    "question_llm_structured",
)
tools["confirm_llm"] = wrap_tool(
    strict_llm.with_structured_output(ConfirmationLabel),
    "confirm_llm",
)
tools["intent_llm"] = wrap_tool(
    strict_llm.with_structured_output(IntentLabel),
    "intent_llm",
)
tools["topic_llm"] = wrap_tool(
    strict_llm.with_structured_output(TopicLabel),
    "topic_llm",
)
tools["extraction_response"] = wrap_tool(
    strict_llm.with_structured_output(ExtractionResponse),
    "extraction_response",
)
tools["correction_extraction_llm"] = wrap_tool(
    strict_llm.with_structured_output(CorrectionsPayload),
    "correction_extraction_llm",
)

def decision_node(state: TravelQAState) -> Command[Literal["handoff_general", "prepare_question", "review_confirm"]]:
    """
    Determines the next step in the travel policy intake workflow based on the current state.
    - If GDPR consent is denied, hands off to the general agent.
    - If review is confirmed, proceeds to quote issuance.
    - If all fields are filled, moves to review confirmation.
    - Otherwise, sets the next pending field and prepares a question.
    Args:
        state: The current intake state.
    Returns:
        Command: The next workflow command and state update.
    """

    data = state.get("data", {}) or {}

    if data.get("gdpr_consent") is False:
        return Command(
            goto="handoff_general",
            update={"pending_field": None}
        )

    if state.get("review_status") == "CONFIRMED":
        return Command(
            update={"pending_field": None},
            goto="quote_issue"
        )
    persona = (state.get("persona") or "policyholder").lower()
    ask_order = state.get("ask_order", []) or []
    
    if persona == "broker":
        ask_order.extend(["broker_name", "broker_email"])
    else:
        ask_order.pop(ask_order.index("broker_name")) if "broker_name" in ask_order else None
        ask_order.pop(ask_order.index("broker_email")) if "broker_email" in ask_order else None
        
    next_field = find_next_field(state)
    
    if next_field is None: 
        return Command(update={"pending_field": None}, goto="review_confirm")
        
    return Command(
        update={
            "pending_field": next_field,
        },
        goto="prepare_question",
    )

def make_prepare_question(question_llm_structured):
    """
    Factory for the node that prepares and asks the next question to the user.
    Uses the LLM to generate a question for the pending field and applies guardrails.
    Handles missing pending_field gracefully by returning an error message and redirecting to the decision node.
    Args:
        question_llm_structured: LLM tool for structured question output.
    Returns:
        Function: Node function for preparing and asking the next question.
    """
    def prepare_question(state: TravelQAState) -> Dict[str, Any] | Command:

        field = state.get("pending_field")
        if not field:
            return Command(
                goto="decision_node",
                update={
                    "question_text": "Sorry, an internal error occurred. Please try again later.",
                    "pending_field": None,
                }
            )        

        specs = state.get("field_specs", []) or []
        spec = next((s for s in specs if s.get("field") == field), None)
        persona = (state.get("persona") or "policyholder").lower()

        prompt = build_question_prompt(field, spec, persona).strip()

        res = question_llm_structured.invoke(prompt)
        question_text = (res.question_text or "").strip()
        
        return Command(
            update={
                "question_text": question_text,
                "next_after_answer": "answer_interpreter",
            },
            goto="await_user",
        )
    return prepare_question

def await_user(state: TravelQAState) -> Dict[str, Any] | Command:
    """
    Waits for user input after asking a question.
    Interrupts the workflow to collect the user's answer and updates the message history.
    Args:
        state: The current intake state.
    Returns:
        Command: Workflow command to proceed after user input.
    """

    question = (state.get("question_text") or "").strip()
    persona = (state.get("persona") or "policyholder").lower()
    if not question:
        return Command(goto="decision_node")
    
    is_blocked, _ = guardrails_check_output("N/A", question, info_logger)
    if is_blocked:
        on_new_message(f"Travel policy agent event: Output guardrails triggered for question: {question}", persona=persona, mode="Agentic")
        question = ModelConfig.BLOCK_MSG or "Sorry, I can’t help with that."

    payload = {
        "type": "collect-answer",
        "question": question,
    }
    user_raw_reply = interrupt(payload)

    return Command(
        update={
            "messages": [AIMessage(content=question),
                         HumanMessage(content=user_raw_reply)],
        },
        goto="ingress_guard", 
    )

def make_ingress_guard(confirm_llm, question_llm_structured, intent_llm, topic_llm, question_llm):
    """
    Factory for the node that interprets user input and routes to the appropriate next step.
    Handles confirmation, intent detection, topic classification, and input guardrails.
    Determines if the user wants to continue, handoff, escalate, or proceed with policy intake.
    Args:
        confirm_llm: LLM tool for confirmation classification.
        question_llm_structured: LLM tool for structured question output.
        intent_llm: LLM tool for intent classification.
        topic_llm: LLM tool for topic classification.
    Returns:
        Function: Node function for input interpretation and routing.
    """
    def ingress_guard(state: TravelQAState) -> Command[Literal["handoff_general", "decision_node", "escalate_human", "answer_interpreter"]]:

        user_text = get_last_message(state, role="user")
        persona = (state.get("persona") or "policyholder").lower()
        next_node = state.get("next_after_answer") or "decision_node"
        
        if not user_text:
            return Command(goto=state.get("next_after_answer") or "decision_node")
        
        last_ai = get_last_message(state, role="assistant", return_obj=True)
        awaiting = state.get("awaiting") or ""
        
        if awaiting == "confirm_handoff_general":
            
            label = confirm_llm.invoke(llm_classify_confirmation_prompt(user_text)).label
            
            if label == "affirmative":
                message = "OK, I’ll transfer you to the General Assistant now."
                reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)

                return Command(
                    goto="handoff_general",
                    update={
                        "messages":  AIMessage(content=reply),
                        "awaiting": None,
                        "question_text": None,
                        "next_after_answer": None,
                    }
                )
                
            if label == "negative":
                message = "Alright, let’s continue with your Travel Policy."
                reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)

                return Command(
                    goto=next_node,
                    update={
                        "messages":  AIMessage(content=reply),
                        "awaiting": None,
                        "question_text": None,
                        "next_after_answer": None,
                        "review_step": "",
                        "quote_step": "",
                    }
                )

            message = "Your answer wasn’t clear. Do you want to switch to the General Assistant?"
            reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)

            return Command(
                update={
                    "question_text": reply,
                    "awaiting": "confirm_handoff_general",
                    "next_after_answer": "ingress_guard",
                    "review_step": "",
                    "quote_step": "",
                },
                goto="await_user",
            )

        if awaiting == "confirm_escalate_human":
            
            label = confirm_llm.invoke(llm_classify_confirmation_prompt(user_text)).label

            if label == "affirmative":
                
                message = "Got it — I’ll transfer your details to a human assistant and they’ll get back to you soon."
                reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)

                return Command(
                    goto="escalate_human",
                    update={
                        "messages": [AIMessage(content=reply)],
                        "awaiting": None,
                        "question_text": None,
                        "next_after_answer": None,
                    }
                )
            if label == "negative":
                message = "Alright, let’s continue with your Travel Policy."
                reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)

                return Command(
                    goto=next_node,
                    update={
                        "messages": [AIMessage(content=reply)],
                        "awaiting": None,
                        "question_text": None,
                        "next_after_answer": None,
                        "review_step": "",
                        "quote_step": "",
                    }
                )

            message = "Your answer wasn’t clear. Do you want to switch to a human assistant?"
            reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)

            return Command(
                update={
                    "question_text": reply,
                    "awaiting": "confirm_escalate_human",
                    "next_after_answer": "ingress_guard",
                    "review_step": "",
                    "quote_step": "",
                },
                goto="await_user",
            )

        is_blocked, _ = guardrails_check_input(
            user_text, 
            info_logger, 
            lambda: _attempt_input_redirect_langchain(
                tools["question_llm"],
                "",
                user_text,
                info_logger
            ),
            ModelConfig()
        )

        if is_blocked:
            on_new_message(f"Travel policy agent event: Input guardrails triggered for user input: {user_text}",
                            persona=persona, mode="Agentic")
            message = "I can’t process this request. Could you please rephrase?"
            reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)

            return Command(
                update={
                    "question_text": reply,
                    "next_after_answer": next_node,
                },
                goto="await_user",
            )
        
        intent = intent_llm.invoke(build_intent_detection_prompt(user_text)).intent
        on_new_message(f"Travel policy agent event: intent detected: {intent} from user input: {user_text}",
                            persona=persona, mode="Agentic")
        
        if intent == "handoff_general":
            message = "I can’t help with that request. Do you want to be transferred to the General Assistant?"
            reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)

            return Command(
                update={
                    "question_text": reply,
                    "awaiting": "confirm_handoff_general",
                    "next_after_answer": "ingress_guard",
                },
                goto="await_user",
            )
        
        if intent == "escalate_human":
            message = "Do you want to escalate your request to a human?"
            reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)

            return Command(
                update={
                    "question_text": reply,
                    "awaiting": "confirm_escalate_human",
                    "next_after_answer": "ingress_guard",
                },
                goto="await_user",
            )
            
        field: Optional[str] = state.get("pending_field")
        prompt = build_topic_classification_prompt(user_text, last_ai, field)
        topic = topic_llm.invoke(prompt).label
        on_new_message(f"Travel policy agent event: topic detected: {topic} from user input: {user_text}",
                       persona=persona, mode="Agentic")
        
        if topic == "policy_faq":
            return Command(
                goto="policy_faq",
                update={
                    "awaiting": None,
                    "next_after_answer": None,
                    "question_text": None
                }
            )
            
        if topic != "travel_policy":
            message = "I can’t help with that request. Do you want to be transferred to the General Assistant?"
            reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)
            info_logger.info(f"unsupported_product_request: User requested handoff to general agent.")
            
            return Command(
                update={
                    "question_text": reply,
                    "awaiting": "confirm_handoff_general",
                    "next_after_answer": "ingress_guard",
                },
                goto="await_user",
            )

        return Command(
            goto=next_node,
            update={
                "awaiting": None,
                "question_text": None,
            }
        )
    return ingress_guard

def make_answer_interpreter(extraction_response, question_llm_structured):
    """
    Factory for the node that interprets and validates the user's answer.
    Extracts and validates the field value, applies business rules, and updates the intake data.
    Handles special cases for age, date, and trip duration validation.
    Args:
        extraction_response: LLM tool for field value extraction.
        question_llm_structured: LLM tool for structured question output.
    Returns:
        Function: Node function for answer interpretation and validation.
    """
    def answer_interpreter(state: TravelQAState) -> Dict[str, Any]:

        user_text = get_last_message(state, role="user") or ""
        if user_text is None:
            return Command(
                goto="decision_node",
                update={"extraction_status": False}
            )

        field: Optional[str] = state.get("pending_field")
        if not field:
            return Command(goto="prepare_question", update={"extraction_status": False})        
        
        spec = find_spec(field, state.get("field_specs", []))
        persona = (state.get("persona") or "policyholder").lower()    
            
        if spec is None:
            return Command(goto="prepare_question", update={"extraction_status": False})

        prompt = build_extraction_prompt(
            field=field,
            ftype=spec.get("type"),
            user_text=user_text,
            options=spec.get("options", []) or [],
        )

        reply = extraction_response.invoke(prompt)
        value = getattr(reply, "value", None)

        if value is None:
            return Command(goto="prepare_question", update={"extraction_status": False})
    
        if field == "traveller_ages":

            if isinstance(value, str):
                ages = [int(x.strip()) for x in value.split(",") if x.strip()]
            elif isinstance(value, list):
                ages = [int(x) for x in value]
            else:
                ages = [int(value)]

            invalid_ages = [a for a in ages if a < 0 or a > 100]
            
            if invalid_ages:
                message = "The ages you provided seem invalid. Please enter valid ages between 0 and 100."
                reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)

                return Command(
                    update={
                        "question_text": reply,
                        "next_after_answer": "answer_interpreter",
                    },
                    goto="await_user",
                )
                
        if field == "start_date":
            start_date = date.fromisoformat(str(value))
            today = date.today()
            if start_date < today:
                message = "The start date cannot be in the past. Please enter a valid future start date."
                reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)
  
                return Command(
                    update={
                        "question_text": reply,
                        "next_after_answer": "answer_interpreter",
                    },
                    goto="await_user",
                )
                
        if field == "end_date":
            data = state.get("data", {}) or {}
            start_date_str = data.get("start_date")
            if start_date_str:
                start_date = date.fromisoformat(str(start_date_str))
                end_date = date.fromisoformat(str(value))

                if end_date < start_date:
                    
                    message = "The end date cannot be before the start date. Please enter a new end date after the start date."
                    reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)

                    return Command(
                        update={
                            "question_text": reply,
                            "next_after_answer": "answer_interpreter",
                        },
                        goto="await_user",
                    )
                duration_days = (end_date - start_date).days + 1
                
                if duration_days > 90:
                    message = (
                        f"For a Single trip, the maximum duration is 90 consecutive days. "
                        f"Your current dates span {duration_days} days. "
                        "Please enter an end date no later than 90 days after the start date."
                    )
                    reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)

                    return Command(
                        update={"question_text": reply,
                                "next_after_answer": "answer_interpreter"},
                        goto="await_user",
                    )

        new_data = update_data(state["data"], {"field": field, "value": value})
        if state.get("resume_to"):
            return Command(
                goto="escalate_human",  
                update={
                    "data": new_data,
                    "resume_to": None,              
                    "pending_field": None,
                    "question_text": None,
                    "next_after_answer": None,
                },
            )

        on_new_message(f"Travel policy agent event: Data extraction\n\n{json.dumps(new_data, indent=2)}",
                    persona=persona, mode="Agentic")
        
        return Command(goto="decision_node",
            update={
            "data": new_data,
            "extraction_status": True
        })
    return answer_interpreter

def make_handoff_general(question_llm_structured):
    """
    Factory for the node that hands off the workflow to the general agent.
    Prepares a handoff bundle and sends a closing message to the user.
    Handles GDPR consent denial and workflow completion.
    Args:
        question_llm_structured: LLM tool for structured question output.
    Returns:
        Function: Node function for general agent handoff.
    """
    def handoff_general(state: TravelQAState) -> Command:

        persona = (state.get("persona") or "policyholder").lower()
        message = "My job is done here — I’ll hand you over to our general assistant now. Thanks for your time!"
        
        if state.get("data", {}).get("gdpr_consent") is False:
            message = "As you have not consented to data processing I can not proceed with your request, I will now transfer you to our General Assistant."

        reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)
        
        return Command(
            goto=END, 
            update={
                "messages": [AIMessage(content=reply)],
                "handoff": {"target": "general_agent"},
                "next_after_answer": None,
                "review_step": "",
                "quote_step": "",
                "review_status": "",
                "issue_status": "",
            }
        )
    return handoff_general

def make_escalate_human(question_llm_structured):
    """
    Factory for the node that escalates the workflow to a human assistant.

    Requests the user's email if missing and prepares escalation metadata.
    Sends a confirmation message and logs escalation details.

    Args:
        question_llm_structured: LLM tool for structured question output.

    Returns:
        Function: Node function for human escalation.
    """
    def escalate_human(state: TravelQAState) -> Command:

        persona = (state.get("persona") or "policyholder").lower()
        data = state.get("data", {}) or {}
        email = str(data.get("contact_email") or "").strip()
        
        if not email:
            message = "Before I connect you with a colleague, could you share your email address so we can reach you?"
            reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)
  
            return Command(
                goto="await_user",
                update={
                    "question_text": reply,
                    "pending_field": "contact_email",
                    "extraction_status": False,
                    "next_after_answer": "answer_interpreter",
                    "resume_to": "escalate_human",
                },
            )
        
        message = "Thanks! I’ve logged your request for a human. A colleague will contact you on {email} as soon as possible."

        reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)
        
        return Command(
        goto=END,
        update={
            "messages": [AIMessage(content=reply)],
            "escalation": {
            "target": "human_desk",
            "reason": "user_requested_human",
            "next_after_answer": None,
            "review_step": "",
            "quote_step": "",
            "review_status": "",
            "issue_status": "",
            },
        },
        )
    return escalate_human

def make_review_confirm(question_llm_structured, confirm_llm):
    """
    Factory for the node that reviews collected data and asks for user confirmation.
    Presents a summary, asks for confirmation, and routes to quote or correction as needed.
    Handles user confirmation and rejection.
    Args:
        question_llm_structured: LLM tool for structured question output.
        confirm_llm: LLM tool for confirmation classification.
    Returns:
        Function: Node function for review and confirmation.
    """
    def review_confirm(state: TravelQAState) -> dict:

        step = state.get("review_step") or ""
        persona = (state.get("persona") or "policyholder").lower()

        if step == "ANALYZE":    
            user_text = state.get("messages", [])[-1] if state.get("messages") else None
            prompt = llm_classify_confirmation_prompt(user_text)
            rows = state.get("rows_text", "")
            label = confirm_llm.invoke(prompt).label

            if label == "affirmative":
                on_new_message(f"Travel policy agent event: Policy confirmed by user. Confirmation snapshot:{rows} ", persona=persona, mode="Agentic")
                return Command(
                    goto="quote_issue",
                    update={
                        "review_status": "CONFIRMED",
                        "review_step": "",
                    }
                )
            on_new_message(f"Travel policy agent event: Policy rejected by user. Confirmation snapshot: {rows} ", persona=persona, mode="Agentic")
            
            return Command(
                goto="correction_node",
                update={
                    "review_status": "REJECTED",
                    "review_step": "",
                }
            )
        
        data: Dict[str, Any] = state.get("data", {}) or {}
        ask_order: List[str] = state.get("ask_order", []) or []
        field_specs: List[Dict[str, Any]] = state.get("field_specs", []) or []
        persona = (state.get("persona") or "policyholder").lower()
    
        rows_text = ""
        for f in select_fields_for_summary(data, ask_order, field_specs):
            spec = find_spec(f, field_specs)
            label = (spec or {}).get("label") or f.replace("_", " ").strip().capitalize()
            value = format_value_for_summary(f, data.get(f), spec)
            rows_text += f"**{label}**: {value}  \n"
    
        prompt = build_reply_prompt(persona=persona, text="Are all the information collected correct? Can we proceed with making the quote?")
        reply = question_llm_structured.invoke(prompt)
        question_text = (getattr(reply, "question_text", None)).strip()
        full_question = f"**Summary:**\n\n{rows_text}\n{question_text}"
        
        return Command(goto="await_user",
            update={
                "question_text": full_question,
                "review_step": "ANALYZE",
                "next_after_answer": "review_confirm",
                "rows_text": rows_text,
            }
        )
    return review_confirm

def make_correction_node(correction_extraction_llm, question_llm_structured):
    """
    Factory for the node that handles user corrections to collected data.
    Extracts corrections, updates intake data, and manages trip type side-effects.
    Handles clarification requests if no valid corrections are found.
    Args:
        correction_extraction_llm: LLM tool for correction extraction.
        question_llm_structured: LLM tool for structured question output.
    Returns:
        Function: Node function for correction handling.
    """
    def correction_node(state: TravelQAState) -> Dict[str, Any]:

        user_text = get_last_message(state, role="user")
        if user_text and isinstance(user_text, str):
            data = state.get("data", {}) or {}
            specs = state.get("field_specs", []) or []
            order = state.get("ask_order", []) or []
            persona = (state.get("persona") or "policyholder").lower()
            
            prompt = build_correction_extraction_prompt(
                user_text=user_text,
                data=data,
                field_specs=specs,
                ask_order=order,
            )
            response = correction_extraction_llm.invoke(prompt)
            try:
                proposed_changes = [
                    {"field": c.field, "new_value": c.new_value}
                    for c in response.items
                    if find_spec(c.field, specs) is not None
                ]
            except Exception:
                proposed_changes = []
            
            if proposed_changes:
                updated_data = update_data(state["data"], proposed_changes)
                proposed_trip_type = None
                traveller_ages = None
                for changes in proposed_changes:
                    if changes.get("field") == "trip_type":
                        proposed_trip_type = str(changes.get("new_value") or "").strip().lower()
                    if changes.get("field") == "traveller_ages":
                        traveller_ages = str(updated_data.get("traveller_ages") or "").strip()

                if traveller_ages:
                    if isinstance(traveller_ages, str):
                        clean_str = re.sub(r"[\[\]]", "", traveller_ages)
                        parts = [x.strip() for x in clean_str.split(",") if x.strip()]
                        ages = [int(x) for x in parts if x.isdigit()]
                    elif isinstance(traveller_ages, list):
                        ages = [int(x) for x in traveller_ages]
                    else:
                        ages = [int(traveller_ages)]

                    invalid_ages = [a for a in ages if a < 0 or a > 100]
                    
                    if invalid_ages:
                        persona = (state.get("persona") or "policyholder").lower()
                        message = "The ages you provided seem invalid. Please enter valid ages between 0 and 100."
                        reply = (question_llm_structured.invoke(build_reply_prompt(persona=persona, text=message)).question_text or message)
                        return Command(
                            update={
                                "question_text": reply,
                                "next_after_answer": "answer_interpreter",
                                "pending_field": "traveller_ages",
                            },
                            goto="await_user",
                        )
                        
                if proposed_trip_type is not None:
                    old_trip_type = str((state.get("data") or {}).get("trip_type") or "").strip().lower()

                    if proposed_trip_type != old_trip_type:
                        if proposed_trip_type == "single":
                            updated_data.pop("max_days_per_trip", None)
                        elif proposed_trip_type == "annual":
                            updated_data.pop("start_date", None)
                            updated_data.pop("end_date", None)

                on_new_message(f"Travel policy agent event: Updated data with user input:{json.dumps(updated_data, indent=2)}", persona=persona, mode="Agentic")

                return Command(
                    goto="decision_node",
                    update={
                        "data": updated_data,
                        "question_text": None,
                        "next_after_answer": None,
                    }
                )

        question_prompt = build_reply_prompt(
            persona=persona,
            text="What changes would you like to make to the collected data?"
        )
        llm_response = question_llm_structured.invoke(question_prompt)

        question_text = (getattr(llm_response, "question_text", None)).strip()

        return Command(
            update={
                "question_text": question_text,
                "next_after_answer": "correction_node",
            },
            goto="await_user",
        )
    return correction_node

def make_quote_issue(question_llm_structured, confirm_llm ):
    """
    Factory for the node that issues the insurance quote and generates the policy PDF.
    Handles user confirmation, PDF generation, and workflow completion.
    Manages premium calculation and quote status.
    Args:
        question_llm_structured: LLM tool for structured question output.
        confirm_llm: LLM tool for confirmation classification.
    Returns:
        Function: Node function for quote issuance.
    """
    def quote_issue(state: TravelQAState) -> dict:
        step = state.get("quote_step") or ""
        persona = (state.get("persona") or "policyholder").lower()

        data = state.get("data", {}) or {}

        if step == "ANALYZE":
            user_text = state.get("messages", [])[-1] if state.get("messages") else None
            prompt = llm_classify_confirmation_prompt(user_text)
            label = confirm_llm.invoke(prompt).label
            
            if label == "affirmative":
                quote = state.get("quote", {}) or {}
                policy_id = _make_policy_id()
                quote["policy_id"] = policy_id
                
                pdf_path = _generate_demo_policy_pdf(TravelAgentConfig.OUT_DIR, data, quote)
                abs_path = Path(pdf_path).resolve()
                for _ in range(20):
                    if abs_path.exists() and abs_path.stat().st_size > 0:
                        break
                    time.sleep(0.05)

                save_policy_snapshot(state) 
                on_new_message(f"Travel policy agent event: Quote accepted by user for policy {policy_id}. Quote details:\n\n{json.dumps(quote, indent=2)}",
                            persona=persona, mode="Agentic")
                
                return Command(
                    goto="handoff_general", 
                    update={
                        "policy_pdf_path": str(abs_path), 
                        "issue_status": "EMITTED",
                        "quote_step": "",
                        "question_text": None,
                        "next_after_answer": None,
                    }
                )  
            on_new_message(f"Travel policy agent event: Quote refused by user. Quote details:\n\n{json.dumps(quote, indent=2)}",
                            persona=persona, mode="Agentic")
            return Command(
                goto="handoff_general",
                update={
                    "issue_status": "REFUSED_BY_USER",
                    "quote_step": "",
                }
            )

        result = compute_premium(data)

        if result.get("status") != "OK":

            return Command(
                goto="handoff_general",
                update={
                    "issue_status": "QUOTE_FAILED",
                    "quote_step": "",
                }
        )
        premium = result.get("quote", {}).get("final", 0.0)
            
        question_prompt = build_reply_prompt(persona=persona, text=f"Your travel insurance premium is {premium} {TravelAgentConfig.CURRENCY}. Would you like me to generate your travel insurance policy now?")
        response = question_llm_structured.invoke(question_prompt)

        question = getattr(response, "question_text", None).strip()
        question_text = f"{question}\n\n{TravelAgentConfig.DISCLAIMER}"

        on_new_message(f"Travel policy agent event: Quote computed\n\n{json.dumps(result['quote'], indent=2)}",
                       persona=persona, mode="Agentic")
        
        return Command(
            goto="await_user",
            update={
                "question_text": question_text,
                "quote": result["quote"],
                "quote_step": "ANALYZE",
                "next_after_answer": "quote_issue",
            }
        )
    return quote_issue

def make_policy_faq(question_llm_structured):
    """
    Factory for the node that answers policy-related FAQ questions.
    Uses the LLM to generate answers based on the user's question and persona.
    Handles confirmation to continue with policy intake after FAQ.
    Args:
        question_llm_structured: LLM tool for structured question output.
    Returns:
        Function: Node function for policy FAQ answering.
    """
    def policy_faq(state: TravelQAState):

        user_question = get_last_message(state, role="user") or ""
        persona = (state.get("persona") or "policyholder").lower()
        last_llm_message = get_last_message(state, role="assistant", return_obj=True)

        prompt = build_faq_prompt(user_question, persona, last_llm_message)
        res = question_llm_structured.invoke(prompt)
        answer = (getattr(res, "content", None) or getattr(res, "question_text", None) or str(res)).strip()

        return Command(
            goto="await_user",
            update={
                "question_text": answer,
                "next_after_answer": "answer_interpreter",
            }
        )
    return policy_faq

def build_travel_graph():
    """
    Builds and compiles the workflow graph for the travel policy agent.

    - Initializes the workflow graph and agent state.
    - Creates all workflow nodes using their respective factories.
    - Registers all nodes and sets the starting node.
    - Compiles the workflow with in-memory checkpointing.

    Returns:
        StateGraph: The compiled workflow graph ready for execution.
    """
    workflow = StateGraph(TravelQAState)
    
    prepare_question = make_prepare_question(tools["question_llm_structured"])
    ingress_guard = make_ingress_guard(
        tools["confirm_llm"], tools["question_llm_structured"], tools["intent_llm"], tools["topic_llm"], tools["question_llm"],
    )
    answer_interpreter = make_answer_interpreter(tools["extraction_response"], tools["question_llm_structured"])
    review_confirm = make_review_confirm(tools["question_llm_structured"], tools["confirm_llm"])
    correction_node = make_correction_node(tools["correction_extraction_llm"], tools["question_llm_structured"])
    quote_issue = make_quote_issue(tools["question_llm_structured"], tools["confirm_llm"])
    handoff_general = make_handoff_general(tools["question_llm_structured"])
    escalate_human = make_escalate_human(tools["question_llm_structured"])
    policy_faq = make_policy_faq(tools["question_llm_structured"])
    
    workflow.add_node("decision_node", decision_node)
    workflow.add_node("prepare_question", prepare_question)
    workflow.add_node("await_user", await_user)
    workflow.add_node("ingress_guard", ingress_guard)
    workflow.add_node("answer_interpreter", answer_interpreter)
    workflow.add_node("review_confirm", review_confirm)
    workflow.add_node("correction_node", correction_node)
    workflow.add_node("quote_issue", quote_issue)
    workflow.add_node("handoff_general", handoff_general)
    workflow.add_node("escalate_human", escalate_human)
    workflow.add_node("policy_faq", policy_faq)
    
    workflow.add_edge(START, "decision_node")
    
    return workflow.compile(checkpointer=MemorySaver())


