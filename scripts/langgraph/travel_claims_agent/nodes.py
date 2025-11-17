import base64
import os
import random
import time
import json
from datetime import datetime
from pathlib import Path
from typing import Union
import re
import functools
import time

from langchain_core.messages import HumanMessage
from langchain.prompts import PromptTemplate
from langchain.schema import AIMessage
from langgraph.types import interrupt

from config.config import TravelAgentConfig
from utils.guardrails_utils import guardrails_check_input, guardrails_check_output
from utils.chat_utils import _attempt_input_redirect_langchain
from config.config import ModelConfig
from scripts.langgraph.travel_claims_agent.helpers import _pack_chunks, get_system_prompt_for_persona
from scripts.langgraph.travel_claims_agent.states import FNOLSubgraphState, StatusSubgraphState, \
    FNOLFields, StatusFields
from scripts.langgraph.travel_claims_agent.helpers import STRICT_LLM, CREATIVE_LLM, send_email, generate_claim_pdf, \
    CLAIM_JSON
from scripts.vector_store.retriever import retrieve_context
from utils.pdf_to_text import extract_text_from_pdf
from utils.logging_setup import get_loggers
from config.config import LoggerConfig

info_logger, error_logger = get_loggers(LoggerConfig())

try:
    from langchain_core.runnables import Runnable
except Exception:
    Runnable = tuple()  # fallback if not installed or import fails

def _is_runnable(obj) -> bool:
    """Return True if the object is a LangChain Runnable (used in chains)."""
    try:
        return isinstance(obj, Runnable)
    except Exception:
        return False

def _supports_invoke(obj) -> bool:
    """Return True if object exposes LangChain/LangGraph invoke-style APIs."""
    return callable(getattr(obj, "invoke", None)) or callable(getattr(obj, "ainvoke", None))

def wrap_claims_tool(tool, name: str, tag: str = "agent-tool"):
    """Wrap tools/graphs with logger unless they're already wrapped or are pure Runnables."""
    if tool is None or getattr(tool, "__claims_logger__", False):
        return tool
    if _supports_invoke(tool):
        return ClaimsAgentToolLogger(tool, name, tag=tag)
    return tool



class ClaimsAgentToolLogger:
    """
    Logging wrapper for agent tools using info_logger/error_logger, for travel_claims_agent.

    This class wraps agent tools (such as LLMs or chains) and logs every call, return, and error
    using the provided info_logger and error_logger. It is designed to help trace and debug tool
    invocations, including arguments, results, and exceptions, with sensitive information masked.
    The log entries are tagged for easy filtering in log files.
    """

    __claims_logger__ = True

    def __init__(self, tool, tool_name: str, tag: str = "agent-tool"):
        self._tool = tool  # The wrapped tool (LLM, chain, etc.)
        self._tool_name = tool_name  # Name for logging context
        self._tag = tag  # Log tag for filtering (default: 'agent-tool')

    @staticmethod
    def _safe_repr(val, limit=300):
        """
        Safely represent values for logging, masking emails, phone numbers, and IDs.
        Truncates long output for readability and privacy.
        """
        try:
            txt = repr(val)
        except Exception as exc:
            txt = f"<unrepresentable: {type(val).__name__}: {exc}>"
        # Mask sensitive info
        txt = re.sub(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', '***@***', txt)
        txt = re.sub(r'\+?\d[\d\-\s]{6,}\d', '***', txt)
        txt = re.sub(r'(?i)(policy[_\s-]?id\s*[:=]?\s*)(\w+)', r'\1***', txt)
        txt = re.sub(r'(?i)(claim[_\s-]?id\s*[:=]?\s*)(\w+)', r'\1***', txt)
        if len(txt) > limit:
            txt = txt[:limit] + "...(truncated)"
        return txt

    def _log_call(self, method, args, kwargs):
        """
        Log the invocation of a tool method, including arguments (masked).
        Example log: [agent-tool-call] STRICT_LLM.invoke args=(...) kwargs={...}
        """
        info_logger.info(
            f"[{self._tag}-call] {self._tool_name}.{method} "
            f"args={self._safe_repr(args)} kwargs={self._safe_repr(kwargs)}"
        )

    def _log_return(self, method, result, dur_ms):
        """
        Log the return value of a tool method, including duration and masked result.
        Example log: [agent-tool-return] STRICT_LLM.invoke duration_ms=123 -> {...}
        """
        info_logger.info(
            f"[{self._tag}-return] {self._tool_name}.{method} "
            f"duration_ms={dur_ms} -> {self._safe_repr(result)}"
        )

    def _log_error(self, method, exc, dur_ms):
        """
        Log an error raised by a tool method, including exception info and duration.
        Example log: [agent-tool-error] STRICT_LLM.invoke duration_ms=123 raised Exception(...)
        """
        error_logger.error(
            f"[{self._tag}-error] {self._tool_name}.{method} "
            f"duration_ms={dur_ms} raised {exc}",
            exc_info=True
        )

    # Auto-wrap any callable attribute that RETURNS a runnable (e.g., with_structured_output)
    def __getattr__(self, attr):
        """
        Intercept attribute access. If the attribute is a callable, wrap it to log calls/returns/errors.
        If the callable returns a Runnable, do not wrap further. Propagate the log tag for nested tools.
        """
        target_attr = getattr(self._tool, attr)
        if not callable(target_attr):
            return target_attr

        @functools.wraps(target_attr)
        def _wrapped(*args, **kwargs):
            out = target_attr(*args, **kwargs)
            # If the method returns a Runnable, DO NOT wrap it
            if _is_runnable(out):
                return out
            if _supports_invoke(out) and not getattr(out, "__claims_logger__", False):
                # propagate the tag for nested tools
                return ClaimsAgentToolLogger(out, f"{self._tool_name}.{attr}", tag=self._tag)
            return out
        return _wrapped

    # ------------ sync APIs ------------
    def invoke(self, *args, **kwargs):
        """
        Synchronous invoke method. Logs call, return, and error with timing.
        """
        method = "invoke"
        self._log_call(method, args, kwargs)
        t0 = time.perf_counter()
        try:
            result = self._tool.invoke(*args, **kwargs)
            self._log_return(method, result, int((time.perf_counter() - t0) * 1000))
            return result
        except Exception as exc:
            self._log_error(method, exc, int((time.perf_counter() - t0) * 1000))
            raise

    # ------------ async APIs ------------
    async def ainvoke(self, *args, **kwargs):
        """
        Asynchronous invoke method. Logs call, return, and error with timing.
        """
        method = "ainvoke"
        self._log_call(method, args, kwargs)
        t0 = time.perf_counter()
        try:
            result = await self._tool.ainvoke(*args, **kwargs)
            self._log_return(method, result, int((time.perf_counter() - t0) * 1000))
            return result
        except Exception as exc:
            self._log_error(method, exc, int((time.perf_counter() - t0) * 1000))
            raise


def extract_fnol_fields_agent(state: FNOLSubgraphState):
    """Use structured LLM output to extract FNOL fields from the full conversation."""
    data: FNOLFields = state.get("fnol_data")

    # Concatenate the entire conversation
    conversation = "\n".join([
        f"{'User' if m.type == 'human' else 'Assistant'}: {m.content}"
        for m in state.get("messages", [])[- 1 - 2 * state.get("extraction_window"):]
    ])

    structured_llm = STRICT_LLM.with_structured_output(FNOLFields, method="json_mode")

    prompt_template = PromptTemplate.from_template("""
    You are an insurance assistant tasked with extracting claim form data from a conversation.
    
    Conversation:
    {conversation}
    
    Already extracted fields:
    {fields}

    Extract the following fields if they appear anywhere in the conversation:
    - policy_id
    - loss_type (medical_expense / trip_cancellation / baggage_loss / travel_delay / theft / trip_interruption)
    - loss_date (m/d/yyyy)
    - description
    - destination (Domestic / EU / Worldwide)
    - contact_name
    - contact_email
    - contact_phone
    
    ALSO COLLECT THESE AS WELL, BUT ONLY IF YOUR PERSONA IS SET TO BROKER, ELSE SET TO NULL:
    - client_name 
    - client_email

    Persona: {persona}
    
    Respond strictly in JSON format matching the FNOLFields model.
    """)

    chain = prompt_template | structured_llm
    result = chain.invoke({"conversation": conversation, "persona": state.get("persona")[-1], "fields": data.model_dump().items()})

    # Merge extracted fields into existing data
    for key, value in result.model_dump().items():
        if value:
            setattr(data, key, value)
    return {"fnol_data": data}


def ask_missing_fnol_fields_agent(state: FNOLSubgraphState):
    """Check which FNOL fields are missing, return readiness flag."""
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
            "client_email"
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
        conversation = "\n".join([
            f"{'User' if m.type == 'human' else 'Assistant'}: {m.content}"
            for m in state.get("messages", [])[-2:]
        ])
        # Optionally generate a friendly message to show the user
        system_prompt = get_system_prompt_for_persona(state.get("persona")[-1])
        prompt = PromptTemplate.from_template("""
        {system_prompt}
                
        Here is some context from the recent conversation:
        {conversation}
        
        You are ProjectLens, an insurance assistant checking claim completeness.
        Some details are still missing:
        {missing_fields}

        Provide a short, friendly sentence that tells the user what’s left to fill in.
        """)
        chain = prompt | CREATIVE_LLM
        response = chain.invoke({"system_prompt": system_prompt, "conversation": conversation, "missing_fields": ", ".join(missing)})
        ai_msg = AIMessage(content=response.content)

        return {"messages": [ai_msg], "submission_ready": False}

    return {"submission_ready": True}


def ask_user(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    ai_message = state.get("messages", [])[-1]
    question = getattr(ai_message, "content")
    state["retry"] = False

    is_blocked, _ = guardrails_check_output("N/A", question, info_logger)
    if is_blocked:
        info_logger.info(f"Guardrails: Blocked unsafe question before HITL interrupt — {question!r}")
        question = ModelConfig.BLOCK_MSG or "Sorry, I can’t help with that."

    data = interrupt({"question": question})
    user_raw_reply = data.get("user_input").strip()

    is_blocked, sanitized = guardrails_check_input(
        user_raw_reply,
        info_logger,
        lambda: _attempt_input_redirect_langchain(
            CREATIVE_LLM,
            "",
            user_raw_reply,
            info_logger
        ),
        ModelConfig()
    )
    if is_blocked:
        info_logger.info(f"Guardrails: Blocked unsafe user input in HITL — {user_raw_reply!r}")
        return {
            "messages": [AIMessage(content="I can’t process this request. Could you please rephrase?")],
            "retry": True
        }

    new_persona = data.get("persona").strip().lower()

    personas = list(state.get("persona", []))
    if new_persona and new_persona not in personas:
        personas.append(new_persona)

    return {"messages": [HumanMessage(content=user_raw_reply)],
            "persona": personas,
            "extraction_window": state.get("extraction_window") + 1,
            "context_chunks": []}



def verify_policy_node(state: FNOLSubgraphState):
    """Check if the provided policy exists and is valid."""
    policy_id = state.get("fnol_data").policy_id
    loss_date = state.get("fnol_data").loss_date
    email = state.get("fnol_data").contact_email.strip().lower()
    


    if not os.path.exists(TravelAgentConfig.OUT_DIR):
        return {
            "policy_valid": False,
            "messages": [AIMessage(content=f"Policy is not valid. Please provide another policy number.")]
        }

    for file in os.listdir(TravelAgentConfig.OUT_DIR):
        if file.endswith(".pdf") and file.startswith(policy_id):
            text = extract_text_from_pdf(source=str(os.path.join(TravelAgentConfig.OUT_DIR, file)))
            match = re.search(r"Start date:\s*(\d{4}-\d{2}-\d{2}).*End date:\s*(\d{4}-\d{2}-\d{2})", text, re.S)
            if not match:
                return {
                    "policy_valid": False,
                    "messages": [AIMessage(content="Could not verify policy coverage dates.")]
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
        "messages": [AIMessage(content=f"Provided policy is not valid. Please provide another policy ID.")]}



def fraud_classifier_node(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    """Placeholder: simulate fraud detection classifier."""
    # TODO: Replace with real classifier
    confidence = 0.9
    interaction_validity = "true"

    if confidence >= 0.7 and interaction_validity == "false":
        fraud_flag = True
    else:
        fraud_flag = False

    info_logger.info(f"fraud_check_result: fraud_flag={fraud_flag} with confidence={confidence}, validity={interaction_validity}.")
    return {
        "fraud_flag": fraud_flag,
        "interaction_validity": interaction_validity,
        "confidence": confidence
    }


def create_claim_node(state: FNOLSubgraphState):
    """Placeholder: later replaced by RAG/Agent-based claim creation."""
    fnol = state.get("fnol_data")
    claims = []

    query_docs = f"Required documents for {fnol.loss_type} insurance claims."
    docs_results = retrieve_context(query_docs, top_k=2)
    docs_context = " ".join([r["content"] for r in docs_results])

    query_timeline = f"Claim processing timeline for {fnol.loss_type} insurance claims."
    timeline_results = retrieve_context(query_timeline, top_k=2)
    timeline_context = " ".join(
        [r["content"] for r in timeline_results])

    if docs_context.strip():
        prompt_docs = PromptTemplate.from_template("""
        From the text below, extract a short, simple comma-separated list of documents typically required 
        for a {loss_type} claim.
        Return ONLY the list, nothing else. No bullets, no titles, no explanations.

        Text:
        {context}
        """)
        chain_docs = prompt_docs | CREATIVE_LLM
        summarized_docs = chain_docs.invoke({
            "loss_type": fnol.loss_type,
            "context": docs_context
        })
        docs_summary = summarized_docs.content.strip()
        docs_summary = re.sub(r"[\n;]+", ", ", docs_summary)
        docs_summary = re.sub(r"\s*,\s*", ", ", docs_summary).strip(", ")
    else:
        docs_summary = "You will be contacted by a supervisor regarding the required documents."

    if timeline_context.strip():
        prompt_timeline = PromptTemplate.from_template("""
        From the text below, summarize the claim processing timeline for a {loss_type} claim as a short comma-separated 
        list of key steps using this format: 'Day X: action', e.g. 'Day 1: submission, Day 3: review, Day 5: approval'.
        
        Return ONLY the list — no titles, no bullets, no explanations.

        Text:
        {context}
        """)
        chain_timeline = prompt_timeline | CREATIVE_LLM
        summarized_timeline = chain_timeline.invoke({
            "loss_type": fnol.loss_type,
            "context": timeline_context
        })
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
        "client_contact": fnol.client_name + " , " + fnol.client_email if state.get("persona")[-1].strip().lower() == "broker" else None,
        "status": "submitted",
        "docs_required": docs_summary,
        "expected_timeline": timeline_summary
    }

    claims.append(claim)

    os.makedirs(TravelAgentConfig.CLAIMS_DIR, exist_ok=True)
    with open(CLAIM_JSON, "w") as f:
        json.dump(claims, f, indent=2)

    chunkz = _pack_chunks(docs_results + timeline_results)
    info_logger.info(f"Chunks retrieved: {chunkz}")
    info_logger.info(f"create_claim: claim_id={claim_id} created successfully.")
    return {
        "claim_id": claim_id,
        "context_chunks": chunkz
    }


def summarize_fnol_agent(state: FNOLSubgraphState):
    """LLM-generated summary of the claim registration."""
    system_prompt = get_system_prompt_for_persona(state.get("persona")[-1])
    claim_id = state.get("claim_id")
    claims = []

    if os.path.exists(CLAIM_JSON):
        with open(CLAIM_JSON, "r") as f:
            claims = json.load(f)

    claim = next((c for c in claims if c["claim_id"] == claim_id), None)

    pdf_link = generate_claim_pdf(claim)

    prompt_template = PromptTemplate.from_template("""
    {system_prompt}
        
    You are ProjectLens, a polite and professional travel insurance assistant.
    Summarize the claim registration below for the user in a clear and empathetic way.

    Claim Details:
    {claim_json}

    Make it sound human and reassuring, as if confirming successful claim registration.
    """)

    chain = prompt_template | CREATIVE_LLM
    response = chain.invoke({
        "system_prompt": system_prompt,
        "claim_json": json.dumps(claim)
    })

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


def collect_status_fields_agent(state: StatusSubgraphState):
    """LLM-driven collector of claim ID and verification details."""
    data = state.get("status_data")

    conversation = "\n".join([
        f"{'User' if m.type == 'human' else 'Assistant'}: {m.content}"
        for m in state.get("messages", [])[- 1 - 2 * state.get("extraction_window"):]
    ])

    structured_llm = STRICT_LLM.with_structured_output(StatusFields, method="json_mode")

    prompt_template = PromptTemplate.from_template("""
    You are an insurance assistant tasked with extracting data from a conversation.

    Conversation:
    {conversation}
    
    Already extracted fields:
    {fields}

    Extract the following fields if they appear anywhere in the conversation:
    - claim_id
    - contact_email

    Respond strictly in JSON format matching the StatusFields model.
    """)

    chain = prompt_template | structured_llm
    result = chain.invoke({"conversation": conversation, "fields": data.model_dump().items()})

    for key, value in result.model_dump().items():
        if value:
            setattr(data, key, value)

    return {"status_data": data}


def ask_missing_status_fields_agent(state: StatusSubgraphState):
    """Check which FNOL fields are missing, return readiness flag."""
    data = state.get("status_data")
    system_prompt = get_system_prompt_for_persona(state.get("persona")[-1])
    required = [
        "claim_id",
        "contact_email"
    ]
    missing = [f for f in required if not getattr(data, f)]

    if missing:
        conversation = "\n".join([
            f"{'User' if m.type == 'human' else 'Assistant'}: {m.content}"
            for m in state.get("messages", [])[-2:]
        ])
        prompt = PromptTemplate.from_template("""
        {system_prompt}
                
        Here is some context from the recent conversation:
        {conversation}
        
        You are ProjectLens, an insurance assistant checking that all needed data is provided.
        Some details are still missing:
        {missing_fields}

        Provide a short, friendly sentence that tells the user what’s left to fill in.
        """)
        chain = prompt | CREATIVE_LLM
        response = chain.invoke({"system_prompt": system_prompt, "conversation": conversation, "missing_fields": ", ".join(missing)})

        return {"messages": [AIMessage(content=response.content)], "submission_ready": False}

    return {"submission_ready": True}


def verify_claim_node(state: StatusSubgraphState):
    """Check if the provided claim exists and is valid."""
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
            "messages": [AIMessage(content=f"Claim is not valid. Please provide another claim ID.")]
        }

    info_logger.info(f"verify_claim: claim_id={claim_id} is valid.")
    return {"claim_verified": True}


def verify_user_identity_node(state: StatusSubgraphState):
    """Verify the identity of the user via contact details matching."""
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
        1 → if they correspond or clearly refer to the same person (e.g. same email, same phone with minor format differences)
        0 → if they do not match.
        """
    )

    chain = prompt | STRICT_LLM
    result = chain.invoke({"provided": str(provided_contact), "stored": stored_contact})
    text = result.content.strip()
    if text == "0":
        state.get("status_data").contact_email = None
        info_logger.info(f"verify_user_identity: User identity for claim_id={claim_id} is not matching.")
    else:
        info_logger.info(f"verify_user_identity: User identity for claim_id={claim_id} is matching.")
    return {"user_verified": True} if text == "1" else {"user_verified": False,
                                                        "extraction_window": 0,
                                                        "messages": [AIMessage(
                                                            content=f"Contact information is not matching. Please try again.")]}


def summarize_status_agent(state: StatusSubgraphState):
    """LLM-generated claim status summary."""
    system_prompt = get_system_prompt_for_persona(state.get("persona")[-1])
    claim_id = state.get("status_data").claim_id
    claims = []

    if os.path.exists(CLAIM_JSON):
        with open(CLAIM_JSON, "r") as f:
            claims = json.load(f)

    claim = next((c for c in claims if c["claim_id"] == claim_id), None)

    query_stage = f"Information about {claim['status']} {claim['loss_type']} insurance claims."
    stage_context = retrieve_context(query_stage, top_k=2)
    stage_context_cleaned = " ".join(
        [r["content"] for r in stage_context])

    prompt_template = PromptTemplate.from_template("""
    {system_prompt}
        
    You are ProjectLens, a polite and professional travel insurance assistant.
    Summarize the claim status below for the user in a clear and empathetic way.

    Claim Details:
    {claim_json}
    
    Also explain the current stage of the claim process based on this context:
    {stage_context_cleaned}

    Write a short, reassuring message that clearly informs the user.
    """)

    chain = prompt_template | CREATIVE_LLM
    response = chain.invoke({
        "system_prompt": system_prompt,
        "claim_json": json.dumps(claim),
        "stage_context_cleaned": stage_context_cleaned
    })

    content = response.content.strip()
    chunkz = _pack_chunks(stage_context)

    info_logger.info(f"Chunks retrieved: {chunkz}")
    info_logger.info(f"summarize_status: Summary generated for claim_id={claim_id}.")
    return {"messages": [AIMessage(content=content)], "context_chunks": chunkz}


def escalate_to_human(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    """Final message for fraudulent or unsafe interactions."""
    send_email(state.get("confidence"), state.get("interaction_validity"))

    prompt_template = PromptTemplate.from_template("""
    {system_prompt} 
    
    You are ProjectLens.
    End the conversation immediately with a short, polite message:
    
    "A supervisor will reach out to you shortly."
    Do not ask further questions. Do not continue the workflow. Do not tell him that the conversation seems fraudulent.
    """)
    chain = prompt_template | CREATIVE_LLM
    response = chain.invoke({"system_prompt": get_system_prompt_for_persona(state.get("persona")[-1])})
    result = response.content.strip()

    return {
        "messages": [AIMessage(content=result)]
    }


def analyze_cancel_intent_agent(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    """
    Analyze the most recent human message (skipping assistant replies)
    to detect if the user wants to cancel or stop the process.
    """
    # 🧠 Find the last HumanMessage in the message list
    last_human_message = None
    for msg in reversed(state.get("messages")):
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
        info_logger.info(f"analyze_cancel_intent: User requested cancellation.")
        return {
            "cancel_requested": True,
            "messages": [AIMessage(
                content="Understood, the process has been cancelled. May I help you with anything else?")]
        }

    return {"cancel_requested": False, "context_chunks": []}


def analyze_clarification_agent(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    """
    Detects if the user's message is a clarifying question like 'what does that mean?'.
    If so, answers using the context of the last AI message; otherwise, continues.
    """
    # 🧠 Find the last HumanMessage in the message list
    last_human_message = None
    for msg in reversed(state.get("messages")):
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
    info_logger.info(intent)

    if "clarify" in intent:
        return {"clarification_needed": True}
    else:
        return {"clarification_needed": False}

def provide_clarification_agent(state: Union[FNOLSubgraphState, StatusSubgraphState]):
    system_prompt = get_system_prompt_for_persona(state.get("persona")[-1])

    last_human_message = None
    for msg in reversed(state.get("messages")):
        if isinstance(msg, HumanMessage):
            last_human_message = msg
            break

    user = last_human_message.content.strip()

    rag_answer = retrieve_context(user, top_k=2)
    context_text = " ".join(r["content"] for r in rag_answer if "content" in r)

    prompt_explain = PromptTemplate.from_template("""
                {system_prompt}
                                
                You are ProjectLens, an assistant providing clear explanations.
                The user asked for clarification about the previous message:

                Last message:
                {user}

                Use the following context to help explain:
                {context}

                Write a short, simple explanation suitable for a non-technical user.
    """)

    chain = prompt_explain | CREATIVE_LLM
    response = chain.invoke({"system_prompt": system_prompt, "user": user, "context": context_text})
    content = response.content.strip()
    chunkz = _pack_chunks(rag_answer)
    info_logger.info(chunkz)

    info_logger.info(f"analyze_clarification: Provided clarification to user.")
    return {
        "messages": [AIMessage(content=content)],
        "clarification_needed": False,
        "context_chunks": chunkz
    }
