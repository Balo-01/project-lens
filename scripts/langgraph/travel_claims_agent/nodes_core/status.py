import json
import os

from langchain.prompts import PromptTemplate
from langchain.schema import AIMessage

from scripts.langgraph.travel_claims_agent.helpers import (
    CLAIM_JSON,
    _require_creative_llm,
    _require_strict_llm,
    get_system_prompt_for_persona,
)
from scripts.langgraph.shared.chunk_utils import _pack_chunks
from scripts.langgraph.travel_claims_agent.nodes_core.context import info_logger
from scripts.langgraph.travel_claims_agent.states import StatusFields, StatusSubgraphState
from scripts.vector_store.retriever import retrieve_context


def collect_status_fields_agent(state: StatusSubgraphState):
    data = state.get("status_data")

    conversation = "\n".join(
        [
            f"{'User' if m.type == 'human' else 'Assistant'}: {m.content}"
            for m in state.get("messages", [])[-1 - 2 * state.get("extraction_window") :]
        ]
    )

    structured_llm = _require_strict_llm().with_structured_output(StatusFields, method="json_mode")

    prompt_template = PromptTemplate.from_template(
        """
    You are an insurance assistant tasked with extracting data from a conversation.

    Conversation:
    {conversation}

    Already extracted fields:
    {fields}

    Extract the following fields if they appear anywhere in the conversation:
    - claim_id
    - contact_email

    Respond strictly in JSON format matching the StatusFields model.
    """
    )

    chain = prompt_template | structured_llm
    result = chain.invoke({"conversation": conversation, "fields": data.model_dump().items()})

    for key, value in result.model_dump().items():
        if value:
            setattr(data, key, value)

    return {"status_data": data}


def ask_missing_status_fields_agent(state: StatusSubgraphState):
    data = state.get("status_data")
    system_prompt = get_system_prompt_for_persona(state.get("persona")[-1])
    required = ["claim_id", "contact_email"]
    missing = [f for f in required if not getattr(data, f)]

    if missing:
        conversation = "\n".join(
            [
                f"{'User' if m.type == 'human' else 'Assistant'}: {m.content}"
                for m in state.get("messages", [])[-2:]
            ]
        )
        prompt = PromptTemplate.from_template(
            """
        {system_prompt}

        Here is some context from the recent conversation:
        {conversation}

        You are ProjectLens, an insurance assistant checking that all needed data is provided.
        Some details are still missing:
        {missing_fields}

        Provide a short, friendly sentence that tells the user what's left to fill in.
        """
        )
        chain = prompt | _require_creative_llm()
        response = chain.invoke(
            {
                "system_prompt": system_prompt,
                "conversation": conversation,
                "missing_fields": ", ".join(missing),
            }
        )

        return {"messages": [AIMessage(content=response.content)], "submission_ready": False}

    return {"submission_ready": True}


def verify_claim_node(state: StatusSubgraphState):
    claim_id = state.get("status_data").claim_id
    claims_records = []

    if os.path.exists(CLAIM_JSON):
        with open(CLAIM_JSON, "r") as f:
            claims_records = json.load(f)

    match = next((p for p in claims_records if p["claim_id"] == claim_id), None)

    if not match:
        state.get("status_data").claim_id = None
        info_logger.info(f"verify_claim: claim_id={claim_id} is not valid.")
        return {
            "claim_verified": False,
            "extraction_window": 0,
            "messages": [AIMessage(content="Claim is not valid. Please provide another claim ID.")],
        }

    info_logger.info(f"verify_claim: claim_id={claim_id} is valid.")
    return {"claim_verified": True}


def verify_user_identity_node(state: StatusSubgraphState):
    claim_id = state.get("status_data").claim_id
    provided_contact = state.get("status_data").contact_email.strip().lower()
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
        1 -> if they correspond or clearly refer to the same person (e.g. same email, same phone with minor format differences)
        0 -> if they do not match.
        """
    )

    chain = prompt | _require_strict_llm()
    result = chain.invoke({"provided": str(provided_contact), "stored": stored_contact})
    text = result.content.strip()
    if text == "0":
        state.get("status_data").contact_email = None
        info_logger.info(f"verify_user_identity: User identity for claim_id={claim_id} is not matching.")
    else:
        info_logger.info(f"verify_user_identity: User identity for claim_id={claim_id} is matching.")
    return (
        {"user_verified": True}
        if text == "1"
        else {
            "user_verified": False,
            "extraction_window": 0,
            "messages": [AIMessage(content="Contact information is not matching. Please try again.")],
        }
    )


def summarize_status_agent(state: StatusSubgraphState, retrieval_deps=None):
    system_prompt = get_system_prompt_for_persona(state.get("persona")[-1])
    claim_id = state.get("status_data").claim_id
    claims = []

    if os.path.exists(CLAIM_JSON):
        with open(CLAIM_JSON, "r") as f:
            claims = json.load(f)

    claim = next((c for c in claims if c["claim_id"] == claim_id), None)

    query_stage = f"Information about {claim['status']} {claim['loss_type']} insurance claims."
    stage_context = (
        retrieve_context(query_stage, retrieval_deps, top_k=2)
        if retrieval_deps is not None
        else []
    )
    stage_context_cleaned = " ".join([r["content"] for r in stage_context])

    prompt_template = PromptTemplate.from_template(
        """
    {system_prompt}

    You are ProjectLens, a polite and professional travel insurance assistant.
    Summarize the claim status below for the user in a clear and empathetic way.

    Claim Details:
    {claim_json}

    Also explain the current stage of the claim process based on this context:
    {stage_context_cleaned}

    Write a short, reassuring message that clearly informs the user.
    """
    )

    chain = prompt_template | _require_creative_llm()
    response = chain.invoke(
        {
            "system_prompt": system_prompt,
            "claim_json": json.dumps(claim),
            "stage_context_cleaned": stage_context_cleaned,
        }
    )

    content = response.content.strip()
    chunkz = _pack_chunks(stage_context)

    info_logger.info(f"Chunks retrieved: {chunkz}")
    info_logger.info(f"summarize_status: Summary generated for claim_id={claim_id}.")
    return {"messages": [AIMessage(content=content)], "context_chunks": chunkz}
