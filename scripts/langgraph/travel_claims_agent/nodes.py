import base64
import os
import random
import json
from datetime import datetime
import time
from pathlib import Path
from config.paths import FRAUD_DEBUG_LOG
from typing import TypeVar, Union, Any
import re

from langchain_core.messages import HumanMessage
from langchain.prompts import PromptTemplate
from langchain.schema import AIMessage
from langgraph.types import interrupt

from config.config import TravelAgentConfig, ModelConfig, LoggerConfig
from utils.guardrails_utils import guardrails_check_input, guardrails_check_output
from utils.chat_utils import _attempt_input_redirect_langchain
from utils.log_safety import sanitize_log_value
from scripts.langgraph.shared.chunk_utils import _pack_chunks
from scripts.langgraph.travel_claims_agent.states import FNOLSubgraphState, StatusSubgraphState, \
    FNOLFields, StatusFields
from scripts.langgraph.travel_claims_agent.helpers import (
    _require_creative_llm,
    _require_strict_llm,
    get_system_prompt_for_persona,
    send_email,
    generate_claim_pdf,
    CLAIM_JSON,
)
from scripts.vector_store.retriever import retrieve_context
from utils.pdf_to_text import extract_text_from_pdf
from utils.logging_setup import get_loggers
from utils.fraud_routing import get_fraud_classifier   


info_logger, error_logger = get_loggers(LoggerConfig())
T = TypeVar("T")



# Try importing Runnable from langchain_core; fallback to tuple if unavailable (for coverage/testing).
try:
    from langchain_core.runnables import Runnable
except ImportError:  # pragma: no cover
    Runnable = tuple()  # harmless fallback

# Utility: Check if an object supports invoke/ainvoke methods (for agent tool wrapping).
def _supports_invoke(obj) -> bool:
    return callable(getattr(obj, "invoke", None)) or callable(getattr(obj, "ainvoke", None))



# Wrapper class for agent tools to provide detailed logging for invoke/ainvoke calls.
class ClaimsAgentToolLogger:
    """
    Logs every call, return, and error for agent tools using fixed tags.
    Use this to wrap agent tools in travel_claims_agent for traceability and debugging.
    """
    __claims_logger__ = True

    def __init__(self, tool, tool_name: str, tag: str = "agent-tool") -> None:
        """
        Args:
            tool: The agent tool to wrap (must support invoke/ainvoke).
            tool_name: Name of the tool for log identification.
            tag: Optional log tag for filtering (default: 'agent-tool').
        """
        self._tool = tool
        self._tool_name = tool_name
        self._tag = tag

    @staticmethod
    def _safe_repr(val, limit=300) -> str:
        """
        Safely represent values for logging, masking sensitive info (emails, phones, IDs).
        Truncates long output for readability.
        """
        try:
            txt = repr(val)
        except Exception as exc:
            txt = f"<unrepresentable: {type(val).__name__}: {exc}>"
        # Mask emails, phone numbers, and IDs in logs
        txt = re.sub(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', '***@***', txt)
        txt = re.sub(r'\+?\d[\d\-\s]{6,}\d', '***', txt)
        txt = re.sub(r'(?i)(policy[_\s-]?id\s*[:=]?\s*)(\w+)', r'\1***', txt)
        txt = re.sub(r'(?i)(claim[_\s-]?id\s*[:=]?\s*)(\w+)', r'\1***', txt)
        if len(txt) > limit:
            txt = txt[:limit] + "...(truncated)"
        return txt

    # ---- fixed-tag loggers ----
    def _log_call(self, method, args, kwargs) -> None:
        """
        Log the invocation of a tool method with arguments.
        """
        info_logger.info(
            f"[agent-tool-call] {self._tool_name}.{method} "
            f"args={self._safe_repr(args)} kwargs={self._safe_repr(kwargs)}"
        )

    def _log_return(self, method, result, dur_ms) -> None:
        """
        Log the successful return of a tool method, including duration and result.
        """
        info_logger.info(
            f"[agent-tool-return] {self._tool_name}.{method} "
            f"duration_ms={dur_ms} -> {self._safe_repr(result)}"
        )

    def _log_error(self, method, exc, dur_ms) -> None:
        """
        Log an error raised during tool method execution, including exception and duration.
        """
        error_logger.error(
            f"[agent-tool-error] {self._tool_name}.{method} "
            f"duration_ms={dur_ms} raised {exc}",
            exc_info=True
        )

    def invoke(self, *args, **kwargs) -> Any:
        """
        Synchronous invoke wrapper. Logs call, result, and errors for the tool's invoke method.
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

    async def ainvoke(self, *args, **kwargs) -> Any:
        """
        Asynchronous invoke wrapper. Logs call, result, and errors for the tool's ainvoke method.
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


# Utility function to wrap agent tools with logging if not already wrapped.
def wrap_claims_tool(tool: T, name: str, tag: str = "agent-tool") -> Union[T, ClaimsAgentToolLogger]:
    """
    Wrap an agent tool with ClaimsAgentToolLogger for logging if it supports invoke/ainvoke.
    Returns the original tool if already wrapped or unsupported.

    Args:
        tool: The agent tool to wrap.
        name: Name for logging identification.
        tag: Optional log tag (default: 'agent-tool').

    Returns:
        ClaimsAgentToolLogger instance or original tool.
    """
    if tool is None or getattr(tool, "__claims_logger__", False):
        return tool
    if _supports_invoke(tool):
        return ClaimsAgentToolLogger(tool, name, tag=tag)
    return tool
# --- end wrapper ------------------------------------------------------------

def extract_fnol_fields_agent(state: FNOLSubgraphState) -> dict:
    """Use structured LLM output to extract FNOL fields from the full conversation."""
    data: FNOLFields = state.get("fnol_data")

    # Concatenate the entire conversation
    conversation = "\n".join([
        f"{'User' if m.type == 'human' else 'Assistant'}: {m.content}"
        for m in state.get("messages", [])[- 1 - 2 * state.get("extraction_window"):]
    ])

    structured_llm = _require_strict_llm().with_structured_output(FNOLFields, method="json_mode")

    prompt_template = PromptTemplate.from_template("""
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
    """)

    chain = prompt_template | structured_llm
    result = chain.invoke({"conversation": conversation, "persona": state.get("persona")[-1], "fields": data.model_dump().items()})

    # Merge extracted fields into existing data
    for key, value in result.model_dump().items():
        if value:
            setattr(data, key, value)

    return {"fnol_data": data}


def ask_missing_fnol_fields_agent(state: FNOLSubgraphState) -> dict:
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
        chain = prompt | _require_creative_llm()
        response = chain.invoke({"system_prompt": system_prompt, "conversation": conversation, "missing_fields": ", ".join(missing)})
        ai_msg = AIMessage(content=response.content)

        return {"messages": [ai_msg], "submission_ready": False}

    return {"submission_ready": True}


def ask_user(state: Union[FNOLSubgraphState, StatusSubgraphState]) -> dict:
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
            _require_creative_llm(),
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



def verify_policy_node(state: FNOLSubgraphState) -> dict:
    """Check if the provided policy exists and is valid."""
    policy_id = state.get("fnol_data").policy_id
    loss_date = state.get("fnol_data").loss_date
    email = state.get("fnol_data").contact_email.strip().lower()

    if not os.path.exists(TravelAgentConfig.OUT_DIR):
        return {
            "policy_valid": False,
            "extraction_window": 0,
            "messages": [AIMessage(content=f"Policy is not valid. Please provide another policy number.")]
        }

    for file in os.listdir(TravelAgentConfig.OUT_DIR):
        if file.endswith(".pdf") and file.startswith(policy_id):
            text = extract_text_from_pdf(source=str(os.path.join(TravelAgentConfig.OUT_DIR, file)))
            match = re.search(r"Start date:\s*(\d{4}-\d{2}-\d{2}).*End date:\s*(\d{4}-\d{2}-\d{2})", text, re.S)
            if not match:
                return {
                    "policy_valid": False,
                    "extraction_window": 0,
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



def fraud_classifier_node(state) -> dict:
    """
    Fraud classifier node — final version (matches notebook behavior).
    
    - Concatenates all user messages into a single string (like in notebook)
    - Runs DeBERTa model once on the full conversation
    - Uses global threshold (0.7)
    """

    threshold = 0.7  
    conversation = []

    info_logger.info(" [fraud_classifier_node] Starting fraud detection...")
    #  Safety: clear old conversation memory when starting a new FNOL
    try:
        from scripts.langgraph.travel_claims_agent.graphs import memory
        if hasattr(memory, "memory"):
            memory.memory = {}
            info_logger.info("[fraud_classifier_node] MemorySaver cache cleared (safety reset).")
    except (ImportError, AttributeError, TypeError) as e:
        info_logger.warning(f"[fraud_classifier_node] Memory reset failed: {e}")

    # --- Detect new claim intent ---
    # --- Filter duplicate claim starts (safety) ---
    if state.get("messages"):
        unique_messages = []
        seen_contents = set()
        for m in state["messages"]:
            if m.content.strip() not in seen_contents:
                unique_messages.append(m)
                seen_contents.add(m.content.strip())
        state["messages"] = unique_messages

    extraction_window = max(1, state.get("extraction_window", 5))
    messages_from_conv_start = state.get("messages_from_conv_start", [])
    messages = state.get("messages", [])

    info_logger.info({
        "node": "fraud_classifier_node",
        "debug": {
            "len_messages": len(messages),
            "len_messages_from_conv_start": len(messages_from_conv_start),
            "extraction_window": extraction_window,
            "last_msg": messages[-1].content if messages else None
        }
    })

   # --- Take only user messages (recent 2 turns is usually enough) ---
    user_msgs = [m.content.strip() for m in messages if getattr(m, "type", None) == "human"]

    # --- Filter near-duplicate messages (based on normalized content) ---
    normalized_msgs = []
    seen_msgs = set()
    for um in user_msgs:
        norm = re.sub(r'\s+', ' ', um.lower().strip())
        # consider același mesaj dacă textul e identic sau foarte similar (80% overlap)
        if any(norm in seen for seen in seen_msgs) or any(seen in norm for seen in seen_msgs):
            continue
        seen_msgs.add(norm)
        normalized_msgs.append(um)

    # --- Reconstruct conversation from filtered user messages ---
    recent_user_text = " | ".join(normalized_msgs[-2:]) if normalized_msgs else ""

    # --- Sanitize and extract only the most recent claim block ---
    full_text = " | ".join([m.content.strip() for m in messages if getattr(m, "type", None) == "human"])
    txt = full_text.strip()

    # 1️⃣ Păstrează doar de la ultimul 'i want to make a claim' încolo
    trigger = "i want to make a claim"
    matches = [m.start() for m in re.finditer(trigger, txt.lower())]
    if matches:
        txt = txt[matches[-1]:]

    # 2️⃣ Extrage toate blocurile 'Policy ... destination: ...' și păstrează doar ultimul complet
    policy_blocks = re.findall(r'(Policy\s+TPL-[A-Za-z0-9-]+.*?destination:\s*\w+)', txt, re.DOTALL)
    if policy_blocks:
        txt = policy_blocks[-1]

    # 3️⃣ Curăță textul de caractere inutile și spații
    txt = re.sub(r'[\n\r]+', ' ', txt)
    txt = re.sub(r'\s{2,}', ' ', txt)
    txt = txt.strip('}" ').replace('""', '"')

    # 4️⃣ Dacă tot ai dubluri FNOL + Policy în același text, taie tot înainte de ultimul 'Policy'
    last_policy_idx = txt.lower().rfind("policy ")
    if last_policy_idx != -1:
        txt = txt[last_policy_idx:]

    conversation_text = txt
    info_logger.info(f"[FRAUD DEBUG] Full concatenated text (sanitized): {conversation_text}")


    # --- Concatenate conversation  ---
    conversation_text = txt if txt else recent_user_text
    info_logger.info(f"[FRAUD DEBUG] Full concatenated text: {conversation_text}")
    # --- Load model safely ---
    try:
        model = get_fraud_classifier()
        info_logger.info("[fraud_classifier_node] Model loaded successfully.")
    except (FileNotFoundError, OSError, RuntimeError, ValueError) as e:
        info_logger.error(f"[fraud_classifier_node] Failed to load classifier: {e}")
        state["interaction_validity"] = "true"
        state["confidence"] = 1.0
        return {"routing_decision": "create_claim_node"}


    try:
        result = model.predict(conversation_text)
        prob_fraud = result.get("prob", 0.0)
        label = "fraudulent" if prob_fraud >= threshold else "true"
        avg_score = prob_fraud
        per_turn_scores = [prob_fraud]

        info_logger.info(f"[FRAUD DEBUG] Full conversation prob={prob_fraud:.3f}, label={label}")
        info_logger.info("──────────────────────────────")
        info_logger.info(f"[DEBUG FRAUD INPUT] Conversation sent to model:\n{conversation_text}")
        info_logger.info(f"[DEBUG FRAUD INPUT] Length (chars): {len(conversation_text)}")
        info_logger.info("──────────────────────────────")


    except (AttributeError, TypeError, ValueError, RuntimeError) as e:
        info_logger.error(f"[fraud_classifier_node] Error running classifier: {e}")
        label, avg_score, per_turn_scores = "true", 1.0, []

    # --- Routing ---
    if label == "fraudulent":
        routing = "escalate"
        info_logger.info("[ALERT] Fraud detected → escalating to human review.")
    else:
        routing = "create_claim_node"
        info_logger.info("[OK] Claim considered legitimate → proceeding with creation.")

    # --- Log for audit ---
    fnol_data = state.get("fnol_data", {})
    raw_policy_id = (
        fnol_data.get("policy_id")
        if isinstance(fnol_data, dict)
        else getattr(fnol_data, "policy_id", None)
    )
    masked_policy_id = sanitize_log_value({"policy_id": raw_policy_id}).get("policy_id")
    safe_conversation_excerpt = sanitize_log_value(conversation_text[:500])

    trace_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "policy_id": masked_policy_id,
        "label": label,
        "confidence": round(float(avg_score), 4),
        "routing_action": routing,
        "persona": state.get("persona")[-1] if state.get("persona") else None,
        "raw_per_turn": [round(s, 4) for s in per_turn_scores],
        "conversation_excerpt": safe_conversation_excerpt,
    }

    FRAUD_DEBUG_LOG_PATH = str(FRAUD_DEBUG_LOG)  # str -> for keeping downstream open()/os.path logic unchanged
    os.makedirs(os.path.dirname(FRAUD_DEBUG_LOG_PATH), exist_ok=True)
    with open(FRAUD_DEBUG_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(trace_entry, ensure_ascii=False) + "\n")
        info_logger.info(
            "[fraud_classifier_node] Fraud trace persisted to logs/fraud_debug_log.jsonl "
            f"policy_id={masked_policy_id} label={trace_entry.get('label')} "
            f"route={trace_entry.get('routing_action')}"
        )


    info_logger.info(f"[fraud_classifier_node] Label={label}, Prob={avg_score:.3f}, Route={routing}")

    # --- Save state ---
    state["interaction_validity"] = label
    state["confidence"] = avg_score
    state["raw_per_turn"] = per_turn_scores
    state["fraud_flag"] = (label == "fraudulent")

    return {"routing_decision": routing}

def create_claim_node(state: FNOLSubgraphState, retrieval_deps):
    """Placeholder: later replaced by RAG/Agent-based claim creation."""
    fnol = state.get("fnol_data")
    claims = []

    query_docs = f"Required documents for {fnol.loss_type} insurance claims."
    docs_results = retrieve_context(query_docs, retrieval_deps, top_k=2)
    docs_context = " ".join([r["content"] for r in docs_results])

    query_timeline = f"Claim processing timeline for {fnol.loss_type} insurance claims."
    timeline_results = retrieve_context(query_timeline, retrieval_deps, top_k=2)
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
        chain_docs = prompt_docs | _require_creative_llm()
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
        chain_timeline = prompt_timeline | _require_creative_llm()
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


def summarize_fnol_agent(state: FNOLSubgraphState) -> dict:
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

    chain = prompt_template | _require_creative_llm()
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


def collect_status_fields_agent(state: StatusSubgraphState) -> dict:
    """LLM-driven collector of claim ID and verification details."""
    data = state.get("status_data")

    conversation = "\n".join([
        f"{'User' if m.type == 'human' else 'Assistant'}: {m.content}"
        for m in state.get("messages", [])[- 1 - 2 * state.get("extraction_window"):]
    ])

    structured_llm = _require_strict_llm().with_structured_output(StatusFields, method="json_mode")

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


def ask_missing_status_fields_agent(state: StatusSubgraphState) -> dict:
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
        chain = prompt | _require_creative_llm()
        response = chain.invoke({"system_prompt": system_prompt, "conversation": conversation, "missing_fields": ", ".join(missing)})

        return {"messages": [AIMessage(content=response.content)], "submission_ready": False}

    return {"submission_ready": True}


def verify_claim_node(state: StatusSubgraphState) -> dict:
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


def verify_user_identity_node(state: StatusSubgraphState) -> dict:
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

    chain = prompt | _require_strict_llm()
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


def summarize_status_agent(state: StatusSubgraphState, retrieval_deps): 
    """LLM-generated claim status summary."""
    system_prompt = get_system_prompt_for_persona(state.get("persona")[-1])
    claim_id = state.get("status_data").claim_id
    claims = []

    if os.path.exists(CLAIM_JSON):
        with open(CLAIM_JSON, "r") as f:
            claims = json.load(f)

    claim = next((c for c in claims if c["claim_id"] == claim_id), None)

    query_stage = f"Information about {claim['status']} {claim['loss_type']} insurance claims."
    stage_context = retrieve_context(query_stage, retrieval_deps, top_k=2)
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

    chain = prompt_template | _require_creative_llm()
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


def escalate_to_human(state: Union[FNOLSubgraphState, StatusSubgraphState]) -> dict:
    """Final message for fraudulent or unsafe interactions."""
    send_email(state.get("confidence"), state.get("interaction_validity"))

    prompt_template = PromptTemplate.from_template("""
    {system_prompt} 
    
    You are ProjectLens.
    End the conversation immediately with a short, polite message:
    
    "A supervisor will reach out to you shortly."
    Do not ask further questions. Do not continue the workflow. Do not tell him that the conversation seems fraudulent.
    """)
    chain = prompt_template | _require_creative_llm()
    response = chain.invoke({"system_prompt": get_system_prompt_for_persona(state.get("persona")[-1])})
    result = response.content.strip()

    return {
        "messages": [AIMessage(content=result)]
    }


def analyze_cancel_intent_agent(state: Union[FNOLSubgraphState, StatusSubgraphState]) -> dict:
    """
    Analyze the most recent human message (skipping assistant replies)
    to detect if the user wants to cancel or stop the process.
    """
    # Dacă e fraudă → nu verifica cancel intent
    if state.get("interaction_validity") == "fraudulent" or state.get("fraud_flag", False):
        info_logger.info("[analyze_cancel_intent] Fraud already detected — skipping cancel intent check.")
        return {"cancel_requested": False, "context_chunks": []}

    # 🧠 Find the last HumanMessage in the message list
    last_human_message = None
    for msg in reversed(state.get("messages", [])):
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

    chain = prompt | _require_strict_llm()
    result = chain.invoke({"user_text": user}).content.strip().lower()

    if "yes" in result:
        info_logger.info(f"analyze_cancel_intent: User requested cancellation.")
        return {
            "cancel_requested": True,
            "messages": [AIMessage(
                content="Understood, the process has been cancelled. May I help you with anything else?")]
        }

    return {"cancel_requested": False, "context_chunks": []}


def analyze_clarification_agent(state: Union[FNOLSubgraphState, StatusSubgraphState]) -> dict:
    """
    Detects if the user's message is a clarifying question like 'what does that mean?'.
    If so, answers using the context of the last AI message; otherwise, continues.
    """
    # --- NU analiza dacă deja e fraudă ---
    if state.get("interaction_validity") == "fraudulent":
        info_logger.info("[analyze_clarification_agent] Fraud already detected — skipping clarification check.")
        return {"clarification_needed": False}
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

    chain = prompt | _require_strict_llm()
    intent = chain.invoke({"user_text": user}).content.strip().lower()
    info_logger.info(intent)

    if "clarify" in intent:
        return {"clarification_needed": True}
    else:
        return {"clarification_needed": False}

def provide_clarification_agent(state: Union[FNOLSubgraphState, StatusSubgraphState], retrieval_deps):    
    system_prompt = get_system_prompt_for_persona(state.get("persona")[-1])
    last_human_message = None
    for msg in reversed(state.get("messages")):
        if isinstance(msg, HumanMessage):
            last_human_message = msg
            break

    user = last_human_message.content.strip()

    rag_answer = retrieve_context(user, retrieval_deps, top_k=2)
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

    chain = prompt_explain | _require_creative_llm()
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
