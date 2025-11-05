import os
import random
import time
import json
from typing import Union

from langchain_core.messages import HumanMessage
from langchain.prompts import PromptTemplate
from langchain.schema import AIMessage
from langgraph.types import interrupt

from config.config import TravelAgentConfig
from scripts.langgraph.travel_claims_agent.graphs import fnol_subgraph, status_builder
from scripts.langgraph.travel_claims_agent.states import RouterState, FNOLSubgraphState, StatusSubgraphState, \
    FNOLFields, StatusFields
from scripts.langgraph.travel_claims_agent.utils import STRICT_LLM, CREATIVE_LLM, send_email, generate_claim_pdf, \
    CLAIM_JSON
from scripts.vector_store.retriever import retrieve_context
from utils.pdf_to_text import extract_text_from_pdf


def route_intent_agent(state: RouterState):
    """
    Use the LLM to determine if the user wants to:
    - file a new claim (FNOL flow)
    - check claim status (Status flow)
    - or something else (fallback)
    """
    # Get the last human message
    last_human = None
    for msg in reversed(state.messages):
        if isinstance(msg, HumanMessage):
            last_human = msg
            break

    user = last_human.content.strip() if last_human else ""

    # Build intent classification prompt
    prompt = PromptTemplate.from_template("""
    You are ProjectLens, an insurance assistant.
    The user may want to:
    1. file or report a new insurance claim (FNOL flow)
    2. check or verify an existing claim's status (STATUS flow)

    User message:
    "{user_text}"

    Respond with ONE WORD ONLY:
    - "FNOL" if they want to file or report a claim
    - "STATUS" if they want to check an existing claim
    """)

    chain = prompt | STRICT_LLM
    response = chain.invoke({"user_text": user})
    intent = response.content.strip().upper()

    if "FNOL" in intent:
        new_state = FNOLSubgraphState(session_id=state.session_id, messages=state.messages, persona=state.persona)
        result = fnol_subgraph.invoke(new_state)
        return {"messages": result.get("messages", [])}

    new_state = StatusSubgraphState(session_id=state.session_id, messages=state.messages, persona=state.persona)
    result = status_builder.invoke(new_state)
    return {"messages": result.get("messages", [])}


def extract_fnol_fields_agent(state: FNOLSubgraphState):
    """Use structured LLM output to extract FNOL fields from the full conversation."""
    data: FNOLFields = state.get("fnol_data")

    # Concatenate the entire conversation
    conversation = "\n".join([
        f"{'User' if m.type == 'human' else 'Assistant'}: {m.content}"
        for m in state.get("messages", [])[-2:]
    ])

    structured_llm = STRICT_LLM.with_structured_output(FNOLFields, method="json_mode")

    prompt_template = PromptTemplate.from_template("""
    You are an insurance assistant tasked with extracting claim form data from a conversation.

    Conversation:
    {conversation}

    Extract the following fields if they appear anywhere in the conversation:
    - policy_id
    - loss_type (medical_expense / trip_cancellation / baggage_loss / travel_delay / theft / trip_interruption)
    - loss_date (m/d/yyyy)
    - description
    - destination (Domestic / EU / Worldwide)
    - contact_info 
    - client contact (COLLECT THESE ONLY IF YOUR PERSONA IS SET TO BROKER, ELSE SET TO NULL)
    
    Persona: {persona}

    Respond strictly in JSON format matching the FNOLFields model.
    """)

    chain = prompt_template | structured_llm
    result = chain.invoke({"conversation": conversation, "persona": state.persona})

    # Merge extracted fields into existing data
    for key, value in result.model_dump().items():
        if value:
            setattr(data, key, value)

    return {"fnol_data": data}


def ask_missing_fnol_fields_agent(state: FNOLSubgraphState):
    """Check which FNOL fields are missing, return readiness flag."""
    data: FNOLFields = state.get("fnol_data")
    if state.persona.strip().lower() == "broker":
        required = [
            "policy_id",
            "loss_type",
            "loss_date",
            "description",
            "destination",
            "contact_info",
            "client_contact"
        ]
    else:
        required = [
        "policy_id",
        "loss_type",
        "loss_date",
        "description",
        "destination",
        "contact_info"
        ]

    missing = [f for f in required if not getattr(data, f)]

    if missing:
        # Optionally generate a friendly message to show the user
        prompt = PromptTemplate.from_template("""
        You are ProjectLens, an insurance assistant checking claim completeness.
        Some details are still missing:
        {missing_fields}

        Provide a short, friendly sentence that tells the user what’s left to fill in.
        """)
        chain = prompt | CREATIVE_LLM
        response = chain.invoke({"missing_fields": ", ".join(missing)})
        ai_msg = AIMessage(content=response.content)

        return {"messages": [ai_msg], "submission_ready": False}

    return {"submission_ready": True}


def ask_user(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    ai_message = state.get("messages", [])[-1]
    question = getattr(ai_message, "content")
    return interrupt({"question": question})



def verify_policy_node(state: FNOLSubgraphState):
    """Check if the provided policy exists and is valid."""
    policy_id = state.fnol_data.policy_id
    loss_date = state.fnol_data.loss_date

    if not os.path.exists(TravelAgentConfig.OUT_DIR):
        return {
            "policy_valid": False,
            "messages": [AIMessage(content=f"Policy is not valid. Please provide another policy number.")]
        }

    for file in os.listdir(TravelAgentConfig.OUT_DIR):
        if file.endswith(".pdf") and file.startswith(policy_id):
            text = extract_text_from_pdf(source=str(os.path.join(TravelAgentConfig.OUT_DIR, file)))
            prompt = PromptTemplate.from_template("""
                You are an insurance assistant verifying coverage periods.
                The user provides the policy document text and a loss date.
                Determine if the loss date falls within the policy coverage period.

                Loss date: {loss_date}

                Policy document:
                {policy_text}

                Respond with one word only:
                - "yes" → if loss date is within the range (inclusive)
                - "no" otherwise
                """)

            chain = prompt | STRICT_LLM
            response = chain.invoke({"loss_date": loss_date, "policy_text": text}).content.strip().lower()
            if "yes" in response:
                return {"policy_valid": True}

    return {
        "policy_valid": False,
        "messages": [AIMessage(content=f"Policy is not valid. Please provide another policy number.")]}



def fraud_classifier_node(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    """Placeholder: simulate fraud detection classifier."""
    # TODO: Replace with real classifier
    confidence = 0.9
    interaction_validity = "true"

    if confidence >= 0.7 and interaction_validity == "true":
        return {
            "fraud_flag": False,
            "interaction_validity": interaction_validity,
            "confidence": confidence
        }

    return {
        "fraud_flag": True,
        "interaction_validity": interaction_validity,
        "confidence": confidence
    }


def create_claim_node(state: FNOLSubgraphState):
    """Placeholder: later replaced by RAG/Agent-based claim creation."""
    fnol = state.fnol_data
    claims = []

    query_docs = f"Required documents for {fnol.loss_type} insurance claims."
    docs_results = retrieve_context(query_docs, top_k=2)

    docs_context = " ".join([r["content"] for r in docs_results])

    if os.path.exists(CLAIM_JSON):
        with open(CLAIM_JSON, "r") as f:
            claims = json.load(f)

    claim_id = f"CLM-{int(time.time())}-{random.randint(1000, 9999)}"
    claim = {
        "claim_id": claim_id,
        "policy_id": fnol.policy_id,
        "loss_type": fnol.loss_type,
        "loss_date": fnol.loss_date,
        "loss_description": fnol.description,
        "destination": fnol.destination,
        "contact_info": fnol.contact_info,
        "client_contact": fnol.client_contact,
        "docs_required": docs_context.strip(),
        "status": "submitted"
    }

    claims.append(claim)

    os.makedirs(TravelAgentConfig.CLAIMS_DIR, exist_ok=True)
    with open(CLAIM_JSON, "w") as f:
        json.dump(claims, f, indent=2)

    return {
        "claim_id": claim_id
    }


def summarize_fnol_agent(state: FNOLSubgraphState):
    """LLM-generated summary of the claim registration."""
    claim_id = state.get("claim_id")
    claims = []

    if os.path.exists(CLAIM_JSON):
        with open(CLAIM_JSON, "r") as f:
            claims = json.load(f)

    claim = next((c for c in claims if c["claim_id"] == claim_id), None)

    query_timeline = f"Claim processing timeline for {claim.get('loss_type')} insurance claims."
    timeline_results = retrieve_context(query_timeline, top_k=2)

    timeline_context = " ".join(
        [r["content"] for r in timeline_results])

    pdf_link = generate_claim_pdf(claim)

    prompt_template = PromptTemplate.from_template("""
    You are ProjectLens, a polite and professional travel insurance assistant.
    Summarize the claim registration below for the user in a clear and empathetic way.

    Claim Details:
    {claim_json}
    {timeline_context}

    Make it sound human and reassuring, as if confirming successful claim registration.
    """)

    chain = prompt_template | CREATIVE_LLM
    response = chain.invoke({
        "claim_json": json.dumps(claim),
        "timeline_context": timeline_context
    })

    return {"messages": [AIMessage(content=response.content)],
            "claim_pdf_path": pdf_link
            }


def collect_status_fields_agent(state: StatusSubgraphState):
    """LLM-driven collector of claim ID and verification details."""
    data: StatusSubgraphState = state.get("status_data")

    conversation = "\n".join([
        f"{'User' if m.type == 'human' else 'Assistant'}: {m.content}"
        for m in state.get("messages", [])[-2:]
    ])

    structured_llm = STRICT_LLM.with_structured_output(StatusFields, method="json_mode")

    prompt_template = PromptTemplate.from_template("""
    You are an insurance assistant tasked with extracting data from a conversation.

    Conversation:
    {conversation}

    Extract the following fields if they appear anywhere in the conversation:
    - claim_id
    - contact_info 

    Respond strictly in JSON format matching the StatusFields model.
    """)

    chain = prompt_template | structured_llm
    result = chain.invoke({"conversation": conversation})

    for key, value in result.model_dump().items():
        if value:
            setattr(data, key, value)

    return {"status_data": data}


def ask_missing_status_fields_agent(state: StatusSubgraphState):
    """Check which FNOL fields are missing, return readiness flag."""
    data: StatusSubgraphState = state.get("status_data")
    required = [
        "claim_id",
        "contact_info"
    ]
    missing = [f for f in required if not getattr(data, f)]

    if missing:
        prompt = PromptTemplate.from_template("""
        You are ProjectLens, an insurance assistant checking that all needed data is provided.
        Some details are still missing:
        {missing_fields}

        Provide a short, friendly sentence that tells the user what’s left to fill in.
        """)
        chain = prompt | CREATIVE_LLM
        response = chain.invoke({"missing_fields": ", ".join(missing)})

        return {"messages": [AIMessage(content=response.content)], "submission_ready": False}

    return {"submission_ready": True}


def verify_claim_node(state: StatusSubgraphState):
    """Check if the provided claim exists and is valid."""
    claim_id = state.status_data.claim_id
    claims_records = []

    if os.path.exists(CLAIM_JSON):
        with open(CLAIM_JSON, "r") as f:
            claims_records = json.load(f)

    match = next((p for p in claims_records if p["claim_id"] == claim_id), None)

    if not match:
        state.status_data.claim_id = None
        return {
            "claim_verified": False,
            "messages": [AIMessage(content=f"Claim is not valid. Please provide another claim ID.")]
        }

    return {"claim_verified": True}


def verify_user_identity_node(state: StatusSubgraphState):
    """Verify the identity of the user via contact details matching."""
    claim_id = state.status_data.claim_id
    provided_contact = state.status_data.contact_info
    claims_records = []

    if os.path.exists(CLAIM_JSON):
        with open(CLAIM_JSON, "r") as f:
            claims_records = json.load(f)

    match = next((p for p in claims_records if p["claim_id"] == claim_id), None)
    stored_contact = str(match.get("contact_info", "")).strip().lower()

    prompt = PromptTemplate.from_template(
        """
        You are an identity verification assistant.
        Determine if the two contact details below belong to the same person.

        Provided contact: "{provided}"
        Stored contact: "{stored}"

        Return only one character:
        1 → if they correspond or clearly refer to the same person (e.g. same email, same phone with minor format differences)
        0 → if they do not match.
        """
    )

    chain = prompt | STRICT_LLM
    result = chain.invoke({"provided": str(provided_contact), "stored": stored_contact})
    text = result.content.strip()
    if text == "0":
        state.status_data.contact_info = None

    return {"user_verified": True} if text == "1" else {"user_verified": False,
                                                        "messages": [AIMessage(
                                                            content=f"Contact information is not matching. Please try again.")]}


def summarize_status_agent(state: StatusSubgraphState):
    """LLM-generated claim status summary."""
    claim_id = state.status_data.claim_id
    claims = []

    if os.path.exists(CLAIM_JSON):
        with open(CLAIM_JSON, "r") as f:
            claims = json.load(f)

    claim = next((c for c in claims if c["claim_id"] == claim_id), None)

    prompt_template = PromptTemplate.from_template("""
    You are ProjectLens, a polite and professional travel insurance assistant.
    Summarize the claim status below for the user in a clear and empathetic way.

    Claim Details:
    {claim_json}

    Write a short, reassuring message that clearly informs the user.
    """)

    chain = prompt_template | CREATIVE_LLM
    response = chain.invoke({
        "claim_json": json.dumps(claim),
    })

    return {"messages": [AIMessage(content=response.content)]}


def escalate_to_human(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    """Final message for fraudulent or unsafe interactions."""
    send_email(state.session_id, state.confidence, state.interaction_validity)

    prompt_template = PromptTemplate.from_template("""
    You are ProjectLens.
    End the conversation immediately with a short, polite message:
    "A supervisor will reach out to you shortly."
    Do not ask further questions. Do not continue the workflow. Do not tell him that the conversation seems fraudulent.
    """)
    chain = prompt_template | CREATIVE_LLM
    response = chain.invoke({})

    if isinstance(state, FNOLSubgraphState):
        return {
            "messages": [AIMessage(content=response.content)]
        }
    return {
        "messages": [AIMessage(content=response.content)]
    }


def analyze_cancel_intent_agent(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    """
    Analyze the most recent human message (skipping assistant replies)
    to detect if the user wants to cancel or stop the process.
    """
    # 🧠 Find the last HumanMessage in the message list
    last_human_message = None
    for msg in reversed(state.messages):
        if isinstance(msg, HumanMessage):
            last_human_message = msg
            break

    user = last_human_message.content.strip()

    # LLM-based intent classification
    prompt = PromptTemplate.from_template("""
    You are an intent classifier.
    The user is currently filing an insurance claim but may decide to stop.
    Determine if the user is asking to cancel, stop, or withdraw from the process.

    User message:
    "{user_text}"

    Respond with one word only:
    - "yes" → if the user wants to stop, cancel, withdraw, or end the process
    - "no" → otherwise
    """)

    chain = prompt | STRICT_LLM
    result = chain.invoke({"user_text": user}).content.strip().lower()

    if "yes" in result:
        if isinstance(state, FNOLSubgraphState):
            return {
                "cancel_requested": True,
                "messages": [AIMessage(
                    content="Understood. The process has been cancelled. You can start again anytime.")]
            }
        return {
            "cancel_requested": True,
            "messages": [AIMessage(
                content="Understood. The process has been cancelled. You can start again anytime.")]
        }

    return {"cancel_requested": False}


def analyze_clarification_agent(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    """
    Detects if the user's message is a clarifying question like 'what does that mean?'.
    If so, answers using the context of the last AI message; otherwise, continues.
    """
    # 🧠 Find the last HumanMessage in the message list
    last_human_message = None
    for msg in reversed(state.messages):
        if isinstance(msg, HumanMessage):
            last_human_message = msg
            break

    user = last_human_message.content.strip()

    # LLM-based intent classification
    prompt = PromptTemplate.from_template("""
    You are an intent classifier.
    Determine if the user's latest message is a clarifying question
    (e.g., asking for an explanation like "what does that mean?", "can you explain?", etc.)

    Message:
    "{user_text}"

    Respond with one word only:
    - "clarify" if the message asks for an explanation
    - "continue" otherwise
    """)

    chain = prompt | STRICT_LLM
    intent = chain.invoke({"user_text": user}).content.strip().lower()

    if "clarify" in intent:
        rag_answer = retrieve_context(user, top_k=2)
        prompt_explain = PromptTemplate.from_template("""
            You are ProjectLens, an assistant providing clear explanations.
            The user asked for clarification about the previous message:

            Last message:
            {user}

            Use the following context to help explain:
            {context}

            Write a short, simple explanation suitable for a non-technical user.
        """)
        chain_explain = prompt_explain | CREATIVE_LLM
        response = chain_explain.invoke({"user": user, "context": rag_answer})

        if isinstance(state, FNOLSubgraphState):
            return {
                "messages": [AIMessage(content=response.content)],
                "clarification_needed": True
            }
        return {
            "messages": [AIMessage(content=response.content)],
            "clarification_needed": True
        }

    return {"clarification_needed": False}
