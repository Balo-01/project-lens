from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START, StateGraph

from config.config import ModelConfig, TravelAgentConfig
from scripts.langgraph.travel_policy_agent.travel_agent_state import TravelQAState
from scripts.langgraph.travel_policy_agent.core.logging_tools import wrap_tool
from scripts.langgraph.travel_policy_agent.core.node_factories import (
    answer_interpreter,
    await_user,
    correction_node,
    decision_node,
    escalate_human,
    handoff_general,
    ingress_guard,
    policy_faq,
    prepare_question,
    quote_issue,
    review_confirm,
)
from scripts.langgraph.travel_policy_agent.core.schemas import (
    ConfirmationLabel,
    CorrectionsPayload,
    ExtractionResponse,
    IntentLabel,
    QuestionResponse,
    TopicLabel,
)
from services.llm_service import llm_service
from utils.openai_monitor import instrument_openai_client

def _build_tools():
    strict_llm = wrap_tool(
        llm_service.get_langchain_chat_model(
            model=ModelConfig.MODEL,
            temperature=TravelAgentConfig.STRICT_LLM_TEMPERATURE,
        ),
        "strict_llm",
    )
    question_llm = wrap_tool(
        llm_service.get_langchain_chat_model(
            model=ModelConfig.MODEL,
            temperature=TravelAgentConfig.QUESTION_LLM_TEMPERATURE,
        ),
        "question_llm",
    )

    tools = {
        "strict_llm": strict_llm,
        "question_llm": question_llm,
    }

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
    return tools


def build_travel_graph():
    instrument_openai_client()
    workflow = StateGraph(TravelQAState)
    tools = _build_tools()

    workflow.add_node("decision_node", decision_node)
    workflow.add_node("prepare_question", prepare_question(tools["question_llm_structured"]))
    workflow.add_node("await_user", await_user)
    workflow.add_node(
        "ingress_guard",
        ingress_guard(
            tools["confirm_llm"],
            tools["question_llm_structured"],
            tools["intent_llm"],
            tools["topic_llm"],
            tools["question_llm"],
        ),
    )
    workflow.add_node(
        "answer_interpreter",
        answer_interpreter(tools["extraction_response"], tools["question_llm_structured"]),
    )
    workflow.add_node("review_confirm", review_confirm(tools["question_llm_structured"], tools["confirm_llm"]))
    workflow.add_node(
        "correction_node",
        correction_node(tools["correction_extraction_llm"], tools["question_llm_structured"]),
    )
    workflow.add_node("quote_issue", quote_issue(tools["question_llm_structured"], tools["confirm_llm"]))
    workflow.add_node("handoff_general", handoff_general(tools["question_llm_structured"]))
    workflow.add_node("escalate_human", escalate_human(tools["question_llm_structured"]))
    workflow.add_node("policy_faq", policy_faq(tools["question_llm_structured"]))

    workflow.add_edge(START, "decision_node")

    return workflow.compile(checkpointer=MemorySaver())
