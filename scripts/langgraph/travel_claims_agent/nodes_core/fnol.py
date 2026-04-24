import base64
import json
import os
import random
import re
import time
from datetime import datetime
from pathlib import Path

from langchain.prompts import PromptTemplate
from langchain.schema import AIMessage

from config.config import TravelAgentConfig
from scripts.langgraph.travel_claims_agent.helpers import (
    CLAIM_JSON,
    _require_creative_llm,
    _require_strict_llm,
    generate_claim_pdf,
    get_system_prompt_for_persona,
)
from scripts.langgraph.shared.chunk_utils import _pack_chunks
from scripts.langgraph.travel_claims_agent.nodes_core.context import info_logger
from scripts.langgraph.travel_claims_agent.states import FNOLFields, FNOLSubgraphState
from scripts.vector_store.retriever import retrieve_context
from utils.pdf_to_text import extract_text_from_pdf


def extract_fnol_fields_agent(state: FNOLSubgraphState):
    data: FNOLFields = state.get("fnol_data")

    conversation = "\n".join(
        [
            f"{'User' if m.type == 'human' else 'Assistant'}: {m.content}"
            for m in state.get("messages", [])[-1 - 2 * state.get("extraction_window") :]
        ]
    )

    structured_llm = _require_strict_llm().with_structured_output(FNOLFields, method="json_mode")

    prompt_template = PromptTemplate.from_template(
        """
    You are an insurance assistant tasked with extracting claim form data from a conversation.

    Conversation:
    {conversation}

    Already extracted fields:
    {fields}

    Extract the following fields if they appear anywhere in the conversation:
    - policy_id
    - loss_type (MUST be exactly one of: medical_expense / trip_cancellation / baggage_loss / travel_delay / theft / trip_interruption)
    - loss_date (m/d/yyyy)
    - description
    - destination (MUST be exactly one of: Domestic / EU / Worldwide)
    - contact_name
    - contact_email
    - contact_phone

    ALSO COLLECT THESE AS WELL, BUT ONLY IF YOUR PERSONA IS SET TO BROKER, ELSE SET TO NULL:
    - client_name
    - client_email

    Persona: {persona}

    Respond strictly in JSON format matching the FNOLFields model. For the loss_type and destination fields, ensure the values match the specified options exactly.
    """
    )

    chain = prompt_template | structured_llm
    result = chain.invoke(
        {
            "conversation": conversation,
            "persona": state.get("persona")[-1],
            "fields": data.model_dump().items(),
        }
    )

    for key, value in result.model_dump().items():
        if value:
            setattr(data, key, value)

    return {"fnol_data": data}


def ask_missing_fnol_fields_agent(state: FNOLSubgraphState):
    data: FNOLFields = state.get("fnol_data")
    if state.get("persona")[-1].strip().lower() == "broker":
        required = [
            "policy_id",
            "loss_type",
            "loss_date",
            "description",
            "destination",
            "contact_name",
            "contact_email",
            "contact_phone",
            "client_name",
            "client_email",
        ]
    else:
        required = [
            "policy_id",
            "loss_type",
            "loss_date",
            "description",
            "destination",
            "contact_name",
            "contact_email",
            "contact_phone",
        ]

    missing = [f for f in required if not getattr(data, f)]

    if data.description and len(data.description.strip()) < 10:
        data.description = None
        missing.append("description (must be at least 10 characters long)")

    if missing:
        conversation = "\n".join(
            [
                f"{'User' if m.type == 'human' else 'Assistant'}: {m.content}"
                for m in state.get("messages", [])[-2:]
            ]
        )
        system_prompt = get_system_prompt_for_persona(state.get("persona")[-1])
        prompt = PromptTemplate.from_template(
            """
        {system_prompt}

        Here is some context from the recent conversation:
        {conversation}

        You are ProjectLens, an insurance assistant checking claim completeness.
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
        ai_msg = AIMessage(content=response.content)

        return {"messages": [ai_msg], "submission_ready": False}

    return {"submission_ready": True}


def verify_policy_node(state: FNOLSubgraphState):
    policy_id = state.get("fnol_data").policy_id
    loss_date = state.get("fnol_data").loss_date
    email = state.get("fnol_data").contact_email.strip().lower()

    if not os.path.exists(TravelAgentConfig.OUT_DIR):
        return {
            "policy_valid": False,
            "extraction_window": 0,
            "messages": [AIMessage(content="Policy is not valid. Please provide another policy number.")],
        }

    for file in os.listdir(TravelAgentConfig.OUT_DIR):
        if file.endswith(".pdf") and file.startswith(policy_id):
            text = extract_text_from_pdf(source=str(os.path.join(TravelAgentConfig.OUT_DIR, file)))
            match = re.search(r"Start date:\s*(\d{4}-\d{2}-\d{2}).*End date:\s*(\d{4}-\d{2}-\d{2})", text, re.S)
            if not match:
                return {
                    "policy_valid": False,
                    "extraction_window": 0,
                    "messages": [AIMessage(content="Could not verify policy coverage dates.")],
                }

            start_date = datetime.strptime(match.group(1), "%Y-%m-%d").date()
            end_date = datetime.strptime(match.group(2), "%Y-%m-%d").date()
            try:
                loss_date_normal = datetime.strptime(loss_date, "%d %B %Y").date()
            except ValueError:
                loss_date_normal = datetime.strptime(loss_date, "%m/%d/%Y").date()

            email_match = re.search(r"email:\s*([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", text, re.I)
            policy_email = email_match.group(1).strip().lower() if email_match else None

            if start_date <= loss_date_normal <= end_date and policy_email == email:
                info_logger.info(f"verify_policy: policy_id={policy_id} is valid.")
                return {"policy_valid": True}

    info_logger.info(f"verify_policy: policy_id={policy_id} is not valid.")
    return {
        "policy_valid": False,
        "extraction_window": 0,
        "messages": [AIMessage(content="Provided policy is not valid. Please provide another policy ID.")],
    }


def create_claim_node(state: FNOLSubgraphState, retrieval_deps):
    if retrieval_deps is None:
        raise ValueError("create_claim_node requires retrieval_deps")

    fnol = state.get("fnol_data")
    claims = []

    query_docs = f"Required documents for {fnol.loss_type} insurance claims."
    docs_results = retrieve_context(query_docs, retrieval_deps, top_k=2)
    docs_context = " ".join([r["content"] for r in docs_results])

    query_timeline = f"Claim processing timeline for {fnol.loss_type} insurance claims."
    timeline_results = retrieve_context(query_timeline, retrieval_deps, top_k=2)
    timeline_context = " ".join([r["content"] for r in timeline_results])

    if docs_context.strip():
        prompt_docs = PromptTemplate.from_template(
            """
        From the text below, extract a short, simple comma-separated list of documents typically required
        for a {loss_type} claim.
        Return ONLY the list, nothing else. No bullets, no titles, no explanations.

        Text:
        {context}
        """
        )
        chain_docs = prompt_docs | _require_creative_llm()
        summarized_docs = chain_docs.invoke({"loss_type": fnol.loss_type, "context": docs_context})
        docs_summary = summarized_docs.content.strip()
        docs_summary = re.sub(r"[\n;]+", ", ", docs_summary)
        docs_summary = re.sub(r"\s*,\s*", ", ", docs_summary).strip(", ")
    else:
        docs_summary = "You will be contacted by a supervisor regarding the required documents."

    if timeline_context.strip():
        prompt_timeline = PromptTemplate.from_template(
            """
        From the text below, summarize the claim processing timeline for a {loss_type} claim as a short comma-separated
        list of key steps using this format: 'Day X: action', e.g. 'Day 1: submission, Day 3: review, Day 5: approval'.

        Return ONLY the list - no titles, no bullets, no explanations.

        Text:
        {context}
        """
        )
        chain_timeline = prompt_timeline | _require_creative_llm()
        summarized_timeline = chain_timeline.invoke({"loss_type": fnol.loss_type, "context": timeline_context})
        timeline_summary = summarized_timeline.content.strip()
        timeline_summary = re.sub(r"[\n;]+", ", ", timeline_summary)
        timeline_summary = re.sub(r"\s*,\s*", ", ", timeline_summary).strip(", ")
    else:
        timeline_summary = "You will be contacted by a supervisor regarding the expected timeline."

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
        "contact_info": fnol.contact_name + " , " + fnol.contact_email + " , " + fnol.contact_phone,
        "client_contact": fnol.client_name + " , " + fnol.client_email
        if state.get("persona")[-1].strip().lower() == "broker"
        else None,
        "status": "submitted",
        "docs_required": docs_summary,
        "expected_timeline": timeline_summary,
    }

    claims.append(claim)

    os.makedirs(TravelAgentConfig.CLAIMS_DIR, exist_ok=True)
    with open(CLAIM_JSON, "w") as f:
        json.dump(claims, f, indent=2)

    chunkz = _pack_chunks(docs_results + timeline_results)
    info_logger.info(f"Chunks retrieved: {chunkz}")
    info_logger.info(f"create_claim: claim_id={claim_id} created successfully.")
    return {"claim_id": claim_id, "context_chunks": chunkz}


def summarize_fnol_agent(state: FNOLSubgraphState):
    system_prompt = get_system_prompt_for_persona(state.get("persona")[-1])
    claim_id = state.get("claim_id")
    claims = []

    if os.path.exists(CLAIM_JSON):
        with open(CLAIM_JSON, "r") as f:
            claims = json.load(f)

    claim = next((c for c in claims if c["claim_id"] == claim_id), None)

    pdf_link = generate_claim_pdf(claim)

    prompt_template = PromptTemplate.from_template(
        """
    {system_prompt}

    You are ProjectLens, a polite and professional travel insurance assistant.
    Summarize the claim registration below for the user in a clear and empathetic way.

    Claim Details:
    {claim_json}

    Make it sound human and reassuring, as if confirming successful claim registration.
    """
    )

    chain = prompt_template | _require_creative_llm()
    response = chain.invoke({"system_prompt": system_prompt, "claim_json": json.dumps(claim)})

    content = response.content.strip()

    if pdf_link:
        file_name = Path(pdf_link).name
        with open(pdf_link, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        content += (
            f'\n\n<a href="data:application/pdf;base64,{b64}" '
            f'download="{file_name}">Click to download your claim summary PDF: ({file_name})</a>'
        )

    info_logger.info(f"summarize_fnol: Summary generated for claim_id={claim_id}, {pdf_link}.")
    return {"messages": [AIMessage(content=content)]}
