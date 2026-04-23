from __future__ import annotations

import json
import re
import time
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END
from langgraph.types import Command, interrupt

from config.config import LoggerConfig, ModelConfig, TravelAgentConfig
from scripts.langgraph.travel_policy_agent.compute_premium import compute_premium
from scripts.langgraph.travel_policy_agent.travel_agent_state import TravelQAState
from scripts.langgraph.travel_policy_agent.utils import (
    _generate_demo_policy_pdf,
    _make_policy_id,
    build_correction_extraction_prompt,
    build_extraction_prompt,
    build_faq_prompt,
    build_intent_detection_prompt,
    build_question_prompt,
    build_reply_prompt,
    build_topic_classification_prompt,
    find_next_field,
    find_spec,
    format_value_for_summary,
    get_last_message,
    llm_classify_confirmation_prompt,
    save_policy_snapshot,
    select_fields_for_summary,
    update_data,
)
from utils.chat_utils import _attempt_input_redirect_langchain
from utils.guardrails_utils import guardrails_check_input, guardrails_check_output
from utils.logging_setup import get_loggers
from utils.openai_monitor import TelemetryContext, log_event


def _get_module_loggers():
    return get_loggers(LoggerConfig())


def _conversation_id_from_state(state: TravelQAState) -> str:
    return (
        state.get("thread_id") or state.get("conversation_id") or "unknown-conversation"
    )


def _telemetry_ctx(state: TravelQAState, persona: Optional[str]) -> TelemetryContext:
    conversation_id = _conversation_id_from_state(state)
    return TelemetryContext(
        conversation_id=conversation_id,
        session_id=conversation_id,
        persona=persona,
        mode="Agentic",
    )


def _log_agent_event(
    state: TravelQAState,
    persona: Optional[str],
    event_name: str,
    payload: Optional[dict] = None,
) -> None:
    log_event(
        ctx=_telemetry_ctx(state, persona),
        event_name=event_name,
        payload=payload or {},
    )


def _cap_user_input(user_text: str, limit: int = 1_000_000) -> str:
    if not isinstance(user_text, str):
        return str(user_text)
    return user_text if len(user_text) <= limit else user_text[:limit]


def decision_node(
    state: TravelQAState,
) -> Command[Literal["handoff_general", "prepare_question", "review_confirm"]]:
    data = state.get("data", {}) or {}

    if data.get("gdpr_consent") is False:
        return Command(goto="handoff_general", update={"pending_field": None})

    if state.get("review_status") == "CONFIRMED":
        return Command(update={"pending_field": None}, goto="quote_issue")

    persona = (state.get("persona") or "policyholder").lower()
    ask_order = state.get("ask_order", []) or []

    if persona == "broker":
        ask_order.extend(["broker_name", "broker_email"])
    else:
        (
            ask_order.pop(ask_order.index("broker_name"))
            if "broker_name" in ask_order
            else None
        )
        (
            ask_order.pop(ask_order.index("broker_email"))
            if "broker_email" in ask_order
            else None
        )

    next_field = find_next_field(state)
    if next_field is None:
        return Command(update={"pending_field": None}, goto="review_confirm")

    return Command(update={"pending_field": next_field}, goto="prepare_question")


def prepare_question(question_llm_structured):
    def _prepare_question(state: TravelQAState) -> Dict[str, Any] | Command:
        field = state.get("pending_field")
        if not field:
            return Command(
                goto="decision_node",
                update={
                    "question_text": "Sorry, an internal error occurred. Please try again later.",
                    "pending_field": None,
                },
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

    return _prepare_question


def await_user(state: TravelQAState) -> Dict[str, Any] | Command:
    question = (state.get("question_text") or "").strip()
    persona = (state.get("persona") or "policyholder").lower()
    if not question:
        return Command(goto="decision_node")
    info_logger, error_logger = _get_module_loggers()

    is_blocked, _ = guardrails_check_output("N/A", question, info_logger)
    if is_blocked:
        _log_agent_event(
            state,
            persona,
            "travel_policy.output_guardrails_triggered",
            {"question": question},
        )
        question = ModelConfig.BLOCK_MSG or "Sorry, I can't help with that."

    payload = {"type": "collect-answer", "question": question}
    user_raw_reply = interrupt(payload)

    return Command(
        update={
            "messages": [
                AIMessage(content=question),
                HumanMessage(content=user_raw_reply),
            ],
        },
        goto="ingress_guard",
    )


def ingress_guard(
    confirm_llm, question_llm_structured, intent_llm, topic_llm, question_llm
):
    def _ingress_guard(
        state: TravelQAState,
    ) -> Command[
        Literal[
            "handoff_general", "decision_node", "escalate_human", "answer_interpreter"
        ]
    ]:
        user_text = get_last_message(state, role="user")
        persona = (state.get("persona") or "policyholder").lower()
        next_node = state.get("next_after_answer") or "decision_node"
        info_logger, error_logger = _get_module_loggers()

        if not user_text:
            return Command(goto=state.get("next_after_answer") or "decision_node")

        last_ai = get_last_message(state, role="assistant", return_obj=True)
        awaiting = state.get("awaiting") or ""

        if awaiting == "confirm_handoff_general":
            label = confirm_llm.invoke(
                llm_classify_confirmation_prompt(user_text)
            ).label

            if label == "affirmative":
                message = "OK, I'll transfer you to the General Assistant now."
                reply = (
                    question_llm_structured.invoke(
                        build_reply_prompt(persona=persona, text=message)
                    ).question_text
                    or message
                )

                return Command(
                    goto="handoff_general",
                    update={
                        "messages": AIMessage(content=reply),
                        "awaiting": None,
                        "question_text": None,
                        "next_after_answer": None,
                    },
                )

            if label == "negative":
                message = "Alright, let's continue with your Travel Policy."
                reply = (
                    question_llm_structured.invoke(
                        build_reply_prompt(persona=persona, text=message)
                    ).question_text
                    or message
                )

                return Command(
                    goto=next_node,
                    update={
                        "messages": AIMessage(content=reply),
                        "awaiting": None,
                        "question_text": None,
                        "next_after_answer": None,
                        "review_step": "",
                        "quote_step": "",
                    },
                )

            message = "Your answer wasn't clear. Do you want to switch to the General Assistant?"
            reply = (
                question_llm_structured.invoke(
                    build_reply_prompt(persona=persona, text=message)
                ).question_text
                or message
            )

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
            label = confirm_llm.invoke(
                llm_classify_confirmation_prompt(user_text)
            ).label

            if label == "affirmative":
                message = "Got it - I'll transfer your details to a human assistant and they'll get back to you soon."
                reply = (
                    question_llm_structured.invoke(
                        build_reply_prompt(persona=persona, text=message)
                    ).question_text
                    or message
                )

                return Command(
                    goto="escalate_human",
                    update={
                        "messages": [AIMessage(content=reply)],
                        "awaiting": None,
                        "question_text": None,
                        "next_after_answer": None,
                    },
                )
            if label == "negative":
                message = "Alright, let's continue with your Travel Policy."
                reply = (
                    question_llm_structured.invoke(
                        build_reply_prompt(persona=persona, text=message)
                    ).question_text
                    or message
                )

                return Command(
                    goto=next_node,
                    update={
                        "messages": [AIMessage(content=reply)],
                        "awaiting": None,
                        "question_text": None,
                        "next_after_answer": None,
                        "review_step": "",
                        "quote_step": "",
                    },
                )

            message = (
                "Your answer wasn't clear. Do you want to switch to a human assistant?"
            )
            reply = (
                question_llm_structured.invoke(
                    build_reply_prompt(persona=persona, text=message)
                ).question_text
                or message
            )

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
                question_llm,
                "",
                user_text,
                info_logger,
            ),
            ModelConfig(),
        )

        if is_blocked:
            _log_agent_event(
                state,
                persona,
                "travel_policy.input_guardrails_triggered",
                {"user_input": _cap_user_input(user_text)},
            )
            message = "I can't process this request. Could you please rephrase?"
            reply = (
                question_llm_structured.invoke(
                    build_reply_prompt(persona=persona, text=message)
                ).question_text
                or message
            )

            return Command(
                update={"question_text": reply, "next_after_answer": next_node},
                goto="await_user",
            )

        intent = intent_llm.invoke(build_intent_detection_prompt(user_text)).intent
        _log_agent_event(
            state,
            persona,
            "travel_policy.intent_detected",
            {"intent": intent, "user_input": _cap_user_input(user_text)},
        )

        if intent == "handoff_general":
            message = "I can't help with that request. Do you want to be transferred to the General Assistant?"
            reply = (
                question_llm_structured.invoke(
                    build_reply_prompt(persona=persona, text=message)
                ).question_text
                or message
            )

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
            reply = (
                question_llm_structured.invoke(
                    build_reply_prompt(persona=persona, text=message)
                ).question_text
                or message
            )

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
        _log_agent_event(
            state,
            persona,
            "travel_policy.topic_detected",
            {"topic": topic, "user_input": _cap_user_input(user_text)},
        )

        if topic == "policy_faq":
            return Command(
                goto="policy_faq",
                update={
                    "awaiting": None,
                    "next_after_answer": None,
                    "question_text": None,
                },
            )

        if topic != "travel_policy":
            message = "I can't help with that request. Do you want to be transferred to the General Assistant?"
            reply = (
                question_llm_structured.invoke(
                    build_reply_prompt(persona=persona, text=message)
                ).question_text
                or message
            )
            info_logger.info(
                "unsupported_product_request: User requested handoff to general agent."
            )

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
            update={"awaiting": None, "question_text": None},
        )

    return _ingress_guard


def answer_interpreter(extraction_response, question_llm_structured):
    def _answer_interpreter(state: TravelQAState) -> Dict[str, Any]:
        user_text = get_last_message(state, role="user") or ""
        if user_text is None:
            return Command(goto="decision_node", update={"extraction_status": False})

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
                reply = (
                    question_llm_structured.invoke(
                        build_reply_prompt(persona=persona, text=message)
                    ).question_text
                    or message
                )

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
                reply = (
                    question_llm_structured.invoke(
                        build_reply_prompt(persona=persona, text=message)
                    ).question_text
                    or message
                )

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
                    reply = (
                        question_llm_structured.invoke(
                            build_reply_prompt(persona=persona, text=message)
                        ).question_text
                        or message
                    )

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
                        "For a Single trip, the maximum duration is 90 consecutive days. "
                        f"Your current dates span {duration_days} days. "
                        "Please enter an end date no later than 90 days after the start date."
                    )
                    reply = (
                        question_llm_structured.invoke(
                            build_reply_prompt(persona=persona, text=message)
                        ).question_text
                        or message
                    )

                    return Command(
                        update={
                            "question_text": reply,
                            "next_after_answer": "answer_interpreter",
                        },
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

        _log_agent_event(
            state,
            persona,
            "travel_policy.data_extracted",
            {"data": new_data},
        )

        return Command(
            goto="decision_node", update={"data": new_data, "extraction_status": True}
        )

    return _answer_interpreter


def handoff_general(question_llm_structured):
    def _handoff_general(state: TravelQAState) -> Command:
        persona = (state.get("persona") or "policyholder").lower()
        message = "My job is done here - I'll hand you over to our general assistant now. Thanks for your time!"

        if state.get("data", {}).get("gdpr_consent") is False:
            message = "As you have not consented to data processing I can not proceed with your request, I will now transfer you to our General Assistant."

        reply = (
            question_llm_structured.invoke(
                build_reply_prompt(persona=persona, text=message)
            ).question_text
            or message
        )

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
            },
        )

    return _handoff_general


def escalate_human(question_llm_structured):
    def _escalate_human(state: TravelQAState) -> Command:
        persona = (state.get("persona") or "policyholder").lower()
        data = state.get("data", {}) or {}
        email = str(data.get("contact_email") or "").strip()

        if not email:
            message = "Before I connect you with a colleague, could you share your email address so we can reach you?"
            reply = (
                question_llm_structured.invoke(
                    build_reply_prompt(persona=persona, text=message)
                ).question_text
                or message
            )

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

        message = "Thanks! I've logged your request for a human. A colleague will contact you on {email} as soon as possible."
        reply = (
            question_llm_structured.invoke(
                build_reply_prompt(persona=persona, text=message)
            ).question_text
            or message
        )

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

    return _escalate_human


def review_confirm(question_llm_structured, confirm_llm):
    def _review_confirm(state: TravelQAState) -> dict:
        step = state.get("review_step") or ""
        persona = (state.get("persona") or "policyholder").lower()

        if step == "ANALYZE":
            user_text = state.get("messages", [])[-1] if state.get("messages") else None
            prompt = llm_classify_confirmation_prompt(user_text)
            rows = state.get("rows_text", "")
            label = confirm_llm.invoke(prompt).label

            if label == "affirmative":
                _log_agent_event(
                    state,
                    persona,
                    "travel_policy.review_confirmed",
                    {"summary_snapshot": rows},
                )
                return Command(
                    goto="quote_issue",
                    update={"review_status": "CONFIRMED", "review_step": ""},
                )

            _log_agent_event(
                state,
                persona,
                "travel_policy.review_rejected",
                {"summary_snapshot": rows},
            )
            return Command(
                goto="correction_node",
                update={"review_status": "REJECTED", "review_step": ""},
            )

        data: Dict[str, Any] = state.get("data", {}) or {}
        ask_order: List[str] = state.get("ask_order", []) or []
        field_specs: List[Dict[str, Any]] = state.get("field_specs", []) or []

        rows_text = ""
        for f in select_fields_for_summary(data, ask_order, field_specs):
            spec = find_spec(f, field_specs)
            label = (spec or {}).get("label") or f.replace(
                "_", " "
            ).strip().capitalize()
            value = format_value_for_summary(f, data.get(f), spec)
            rows_text += f"**{label}**: {value}  \n"

        prompt = build_reply_prompt(
            persona=persona,
            text="Are all the information collected correct? Can we proceed with making the quote?",
        )
        reply = question_llm_structured.invoke(prompt)
        question_text = (getattr(reply, "question_text", None)).strip()
        full_question = f"**Summary:**\n\n{rows_text}\n{question_text}"

        return Command(
            goto="await_user",
            update={
                "question_text": full_question,
                "review_step": "ANALYZE",
                "next_after_answer": "review_confirm",
                "rows_text": rows_text,
            },
        )

    return _review_confirm


def correction_node(correction_extraction_llm, question_llm_structured):
    def _correction_node(state: TravelQAState) -> Dict[str, Any]:
        user_text = get_last_message(state, role="user")
        persona = (state.get("persona") or "policyholder").lower()

        if user_text and isinstance(user_text, str):
            data = state.get("data", {}) or {}
            specs = state.get("field_specs", []) or []
            order = state.get("ask_order", []) or []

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
                        proposed_trip_type = (
                            str(changes.get("new_value") or "").strip().lower()
                        )
                    if changes.get("field") == "traveller_ages":
                        traveller_ages = str(
                            updated_data.get("traveller_ages") or ""
                        ).strip()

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
                        message = "The ages you provided seem invalid. Please enter valid ages between 0 and 100."
                        reply = (
                            question_llm_structured.invoke(
                                build_reply_prompt(persona=persona, text=message)
                            ).question_text
                            or message
                        )
                        return Command(
                            update={
                                "question_text": reply,
                                "next_after_answer": "answer_interpreter",
                                "pending_field": "traveller_ages",
                            },
                            goto="await_user",
                        )

                if proposed_trip_type is not None:
                    old_trip_type = (
                        str((state.get("data") or {}).get("trip_type") or "")
                        .strip()
                        .lower()
                    )

                    if proposed_trip_type != old_trip_type:
                        if proposed_trip_type == "single":
                            updated_data.pop("max_days_per_trip", None)
                        elif proposed_trip_type == "annual":
                            updated_data.pop("start_date", None)
                            updated_data.pop("end_date", None)

                _log_agent_event(
                    state,
                    persona,
                    "travel_policy.data_corrected",
                    {"updated_data": updated_data},
                )

                return Command(
                    goto="decision_node",
                    update={
                        "data": updated_data,
                        "question_text": None,
                        "next_after_answer": None,
                    },
                )

        question_prompt = build_reply_prompt(
            persona=persona,
            text="What changes would you like to make to the collected data?",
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

    return _correction_node


def quote_issue(question_llm_structured, confirm_llm):
    def _quote_issue(state: TravelQAState) -> dict:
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

                pdf_path = _generate_demo_policy_pdf(
                    TravelAgentConfig.OUT_DIR, data, quote
                )
                abs_path = Path(pdf_path).resolve()
                for _ in range(20):
                    if abs_path.exists() and abs_path.stat().st_size > 0:
                        break
                    time.sleep(0.05)

                save_policy_snapshot(state)
                _log_agent_event(
                    state,
                    persona,
                    "travel_policy.quote_accepted",
                    {"policy_id": policy_id, "quote": quote},
                )

                return Command(
                    goto="handoff_general",
                    update={
                        "policy_pdf_path": str(abs_path),
                        "issue_status": "EMITTED",
                        "quote_step": "",
                        "question_text": None,
                        "next_after_answer": None,
                    },
                )

            _log_agent_event(
                state,
                persona,
                "travel_policy.quote_refused",
                {"policy_id": policy_id, "quote": quote},
            )
            return Command(
                goto="handoff_general",
                update={"issue_status": "REFUSED_BY_USER", "quote_step": ""},
            )

        result = compute_premium(data)

        if result.get("status") != "OK":
            return Command(
                goto="handoff_general",
                update={"issue_status": "QUOTE_FAILED", "quote_step": ""},
            )

        premium = result.get("quote", {}).get("final", 0.0)

        question_prompt = build_reply_prompt(
            persona=persona,
            text=f"Your travel insurance premium is {premium} {TravelAgentConfig.CURRENCY}. Would you like me to generate your travel insurance policy now?",
        )
        response = question_llm_structured.invoke(question_prompt)

        question = getattr(response, "question_text", None).strip()
        question_text = f"{question}\n\n{TravelAgentConfig.DISCLAIMER}"

        _log_agent_event(
            state,
            persona,
            "travel_policy.quote_computed",
            {"quote": result.get("quote")},
        )

        return Command(
            goto="await_user",
            update={
                "question_text": question_text,
                "quote": result["quote"],
                "quote_step": "ANALYZE",
                "next_after_answer": "quote_issue",
            },
        )

    return _quote_issue


def policy_faq(question_llm_structured):
    def _policy_faq(state: TravelQAState):
        user_question = get_last_message(state, role="user") or ""
        persona = (state.get("persona") or "policyholder").lower()
        last_llm_message = get_last_message(state, role="assistant", return_obj=True)

        prompt = build_faq_prompt(user_question, persona, last_llm_message)
        res = question_llm_structured.invoke(prompt)
        answer = (
            getattr(res, "content", None)
            or getattr(res, "question_text", None)
            or str(res)
        ).strip()

        return Command(
            goto="await_user",
            update={"question_text": answer, "next_after_answer": "answer_interpreter"},
        )

    return _policy_faq
