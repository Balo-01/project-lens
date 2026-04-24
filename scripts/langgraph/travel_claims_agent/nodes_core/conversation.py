from typing import Union

from langchain.prompts import PromptTemplate
from langchain.schema import AIMessage
from langchain_core.messages import HumanMessage
from langgraph.types import interrupt

from config.config import ModelConfig
from scripts.langgraph.travel_claims_agent.helpers import (
    _require_creative_llm,
    _require_strict_llm,
    get_system_prompt_for_persona,
    send_email,
)
from scripts.langgraph.shared.chunk_utils import _pack_chunks
from scripts.langgraph.travel_claims_agent.nodes_core.context import info_logger
from scripts.langgraph.travel_claims_agent.states import FNOLSubgraphState, StatusSubgraphState
from scripts.vector_store.retriever import retrieve_context
from utils.chat_utils import _attempt_input_redirect_langchain
from utils.guardrails_utils import guardrails_check_input, guardrails_check_output


def ask_user(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    ai_message = state.get("messages", [])[-1]
    question = getattr(ai_message, "content")
    state["retry"] = False

    is_blocked, _ = guardrails_check_output("N/A", question, info_logger)
    if is_blocked:
        info_logger.info(f"Guardrails: Blocked unsafe question before HITL interrupt - {question!r}")
        question = ModelConfig.BLOCK_MSG or "Sorry, I can't help with that."

    data = interrupt({"question": question})
    user_raw_reply = data.get("user_input").strip()

    is_blocked, sanitized = guardrails_check_input(
        user_raw_reply,
        info_logger,
        lambda: _attempt_input_redirect_langchain(
            _require_creative_llm(),
            "",
            user_raw_reply,
            info_logger,
        ),
        ModelConfig(),
    )
    if is_blocked:
        info_logger.info(f"Guardrails: Blocked unsafe user input in HITL - {user_raw_reply!r}")
        return {
            "messages": [AIMessage(content="I can't process this request. Could you please rephrase?")],
            "retry": True,
        }

    new_persona = data.get("persona").strip().lower()

    personas = list(state.get("persona", []))
    if new_persona and new_persona not in personas:
        personas.append(new_persona)

    return {
        "messages": [HumanMessage(content=user_raw_reply)],
        "persona": personas,
        "extraction_window": state.get("extraction_window") + 1,
        "context_chunks": [],
    }


def escalate_to_human(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    send_email(state.get("confidence"), state.get("interaction_validity"))

    prompt_template = PromptTemplate.from_template(
        """
    {system_prompt}

    You are ProjectLens.
    End the conversation immediately with a short, polite message:

    "A supervisor will reach out to you shortly."
    Do not ask further questions. Do not continue the workflow. Do not tell him that the conversation seems fraudulent.
    """
    )
    chain = prompt_template | _require_creative_llm()
    response = chain.invoke({"system_prompt": get_system_prompt_for_persona(state.get("persona")[-1])})
    result = response.content.strip()

    return {"messages": [AIMessage(content=result)]}


def analyze_cancel_intent_agent(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    if state.get("interaction_validity") == "fraudulent" or state.get("fraud_flag", False):
        info_logger.info("[analyze_cancel_intent] Fraud already detected - skipping cancel intent check.")
        return {"cancel_requested": False, "context_chunks": []}

    last_human_message = None
    for msg in reversed(state.get("messages", [])):
        if isinstance(msg, HumanMessage):
            last_human_message = msg
            break

    user = last_human_message.content.strip()

    prompt = PromptTemplate.from_template(
        """
    You are an intent classifier.
    The user is currently filing an insurance claim but may decide to stop.
    Determine if the user is asking to cancel, stop, or withdraw from the process.

    User message:
    "{user_text}"

    Respond with one word only:
    - "yes" -> if the user wants to stop, cancel, withdraw, or end the process
    - "no" -> otherwise
    """
    )

    chain = prompt | _require_strict_llm()
    result = chain.invoke({"user_text": user}).content.strip().lower()

    if "yes" in result:
        info_logger.info("analyze_cancel_intent: User requested cancellation.")
        return {
            "cancel_requested": True,
            "messages": [
                AIMessage(content="Understood, the process has been cancelled. May I help you with anything else?")
            ],
        }

    return {"cancel_requested": False, "context_chunks": []}


def analyze_clarification_agent(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    if state.get("interaction_validity") == "fraudulent":
        info_logger.info("[analyze_cancel_intent] Fraud already detected - skipping cancel intent check.")
        return {"cancel_requested": False}

    last_human_message = None
    for msg in reversed(state.get("messages")):
        if isinstance(msg, HumanMessage):
            last_human_message = msg
            break

    user = last_human_message.content.strip()

    prompt = PromptTemplate.from_template(
        """
    You are an intent classifier.
    Determine if the user's latest message is a clarifying question
    (e.g., asking for an explanation like "what does that mean?", "can you explain?", etc.)

    Message:
    "{user_text}"

    Respond with one word only:
    - "clarify" if the message asks for an explanation
    - "continue" otherwise
    """
    )

    chain = prompt | _require_strict_llm()
    intent = chain.invoke({"user_text": user}).content.strip().lower()
    info_logger.info(intent)

    if "clarify" in intent:
        return {"clarification_needed": True}
    else:
        return {"clarification_needed": False}


def provide_clarification_agent(state: Union[FNOLSubgraphState, StatusSubgraphState], retrieval_deps=None):
    system_prompt = get_system_prompt_for_persona(state.get("persona")[-1])

    last_human_message = None
    for msg in reversed(state.get("messages")):
        if isinstance(msg, HumanMessage):
            last_human_message = msg
            break

    user = last_human_message.content.strip()

    rag_answer = (
        retrieve_context(user, retrieval_deps, top_k=2)
        if retrieval_deps is not None
        else []
    )
    context_text = " ".join(r["content"] for r in rag_answer if "content" in r)

    prompt_explain = PromptTemplate.from_template(
        """
                {system_prompt}

                You are ProjectLens, an assistant providing clear explanations.
                The user asked for clarification about the previous message:

                Last message:
                {user}

                Use the following context to help explain:
                {context}

                Write a short, simple explanation suitable for a non-technical user.
    """
    )

    chain = prompt_explain | _require_creative_llm()
    response = chain.invoke({"system_prompt": system_prompt, "user": user, "context": context_text})
    content = response.content.strip()
    chunkz = _pack_chunks(rag_answer)
    info_logger.info(chunkz)

    info_logger.info("analyze_clarification: Provided clarification to user.")
    return {
        "messages": [AIMessage(content=content)],
        "clarification_needed": False,
        "context_chunks": chunkz,
    }
