import os
import smtplib
import textwrap
from email.mime.text import MIMEText
import random
from typing import List, Dict, Any

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from config.config import ModelConfig, TravelAgentConfig
from config.settings import AppSettings, EmailSettings
from langchain_openai import ChatOpenAI
from utils.logging_setup import get_loggers
from config.config import LoggerConfig
from utils.prompt_utils import generate_system_prompt, Persona, Tone, Domain
from services.llm_service import llm_service

info_logger, error_logger = get_loggers(LoggerConfig())

STRICT_LLM: ChatOpenAI | None = None
CREATIVE_LLM: ChatOpenAI | None = None
_EMAIL_SETTINGS: EmailSettings | None = None


def configure_claims_agent(settings: AppSettings) -> None:
    global STRICT_LLM, CREATIVE_LLM, _EMAIL_SETTINGS

    STRICT_LLM = llm_service.get_langchain_chat_model(
        model=ModelConfig.MODEL,
        temperature=TravelAgentConfig.STRICT_LLM_TEMPERATURE,
    )
    CREATIVE_LLM = llm_service.get_langchain_chat_model(
        model=ModelConfig.MODEL,
        temperature=TravelAgentConfig.QUESTION_LLM_TEMPERATURE,
    )
    _EMAIL_SETTINGS = settings.email


def _require_strict_llm() -> ChatOpenAI:
    if STRICT_LLM is None:
        raise RuntimeError(
            "Claims agent is not configured. Call configure_claims_agent() from the app entrypoint."
        )
    return STRICT_LLM


def _require_creative_llm() -> ChatOpenAI:
    if CREATIVE_LLM is None:
        raise RuntimeError(
            "Claims agent is not configured. Call configure_claims_agent() from the app entrypoint."
        )
    return CREATIVE_LLM


def _require_email_settings() -> EmailSettings:
    if _EMAIL_SETTINGS is None:
        raise RuntimeError(
            "Claims agent email settings are not configured. Call configure_claims_agent() from the app entrypoint."
        )
    return _EMAIL_SETTINGS

CLAIM_JSON = os.path.join(TravelAgentConfig.CLAIMS_DIR, "claims_records.json")

def _pack_chunk(c: Dict[str, Any]) -> Dict[str, Any]:
    """
    Shape a raw retriever chunk into the structure expected by coverage_answer.py.

    Output keys:
      - content: str
      - document_source: str
      - chunk_id: int | str
      - chunk_metadata: {"page": int}
      - cosine_score: float
      - ensemble_score: float
    """
    out: Dict[str, Any] = {}

    # content
    content = c.get("content") or c.get("page_content") or c.get("text") or ""
    out["content"] = str(content)

    md = c.get("metadata") or {}

    # document_source
    doc_src = c.get("document_source") or md.get("document_source") or md.get("source")
    if doc_src is not None:
        out["document_source"] = str(doc_src)

    # chunk_id
    cid = c.get("chunk_id") or md.get("chunk_id") or c.get("id") or md.get("id")
    if cid is not None:
        try:
            out["chunk_id"] = int(cid) if str(cid).isdigit() else str(cid)
        except (TypeError, ValueError):
            out["chunk_id"] = str(cid)

    # chunk_metadata.page
    page = (c.get("chunk_metadata") or {}).get("page")
    if page is None:
        page = md.get("page")
    if page is not None:
        try:
            page = int(page)
        except (TypeError, ValueError):
            pass
        out["chunk_metadata"] = {"page": page}

    # cosine_score
    cos = c.get("cosine_score")
    if cos is None:
        cos = md.get("cosine_score") or c.get("score")
    if cos is not None:
        try:
            out["cosine_score"] = float(cos)
        except (TypeError, ValueError):
            pass

    # ensemble_score (optional)
    ens = c.get("ensemble_score") or md.get("ensemble_score")
    if ens is not None:
        try:
            out["ensemble_score"] = float(ens)
        except (TypeError, ValueError):
            pass

    return out


def _pack_chunks(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Map a list of raw chunks to a JSON-safe list of chunk dictionaries.

    Args:
        chunks: List of raw chunk dictionaries from the retriever.
    """
    return [_pack_chunk(c) for c in chunks]

def get_system_prompt_for_persona(persona: str) -> str:
    """
    Dynamically generate the system prompt based on the current persona.
    Personas: broker | policyholder | prospect (default)
    """
    persona = (persona or "policyholder").strip().lower()

    if persona == "broker":
        return generate_system_prompt(
            Persona.BROKER,
            Tone.BROKER_USER_TONE,
            Domain.INSURANCE_DOMAIN_PROMPT,
        )

    if persona == "policyholder":
        return generate_system_prompt(
            Persona.POLICYHOLDER,
            Tone.POLICYHOLDER_USER_TONE,
            Domain.INSURANCE_DOMAIN_PROMPT,
        )

    # fallback
    return generate_system_prompt(
        Persona.PROSPECT,
        Tone.PROSPECT_USER_TONE,
        Domain.INSURANCE_DOMAIN_PROMPT,
    )

def send_email(confidence: float, interaction_validity: str) -> None:
    """
    Sends an email alert to a random human agent when a fraudulent claim is detected.
    Returns a confirmation message.
    """
    email_settings = _require_email_settings()
    if not email_settings.agent_emails:
        info_logger.info("No agent email addresses configured.")
        return

    if not email_settings.user or not email_settings.password:
        info_logger.info("Email credentials are not fully configured.")
        return

    recipients = list(email_settings.agent_emails)
    target_email = random.choice(recipients)

    subject = "Revision required – Fraudulent situation detected"
    body = (
        f"Fraudulent interaction detected by ProjectLens chatbot.\n\n"
        f"Interaction validity: {interaction_validity}\n"
        f"Confidence score: {confidence}\n\n"
        f"Please review the conversation immediately."
    )

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = email_settings.user
    msg["To"] = target_email

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(email_settings.user, email_settings.password)
            server.send_message(msg)
        info_logger.info(f"Email sent to {target_email} regarding fraudulent session.")
    except (smtplib.SMTPException, OSError, ValueError) as e:
        error_logger.error(f"Failed to send email: {e}")


def generate_claim_pdf(claim: Dict) -> str:
    """
    Generates an in-memory PDF for a claim and returns a base64 download link.
    """
    claim_id = claim.get("claim_id")
    os.makedirs(TravelAgentConfig.CLAIMS_DIR, exist_ok=True)
    pdf_path = os.path.join(TravelAgentConfig.CLAIMS_DIR, f"{claim_id}.pdf")

    c = canvas.Canvas(pdf_path, pagesize=A4)
    width, height = A4
    y = height - 50

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, f"Claim Summary Report - {claim.get('claim_id', 'Unknown')}")
    y -= 40

    c.setFont("Helvetica", 12)
    for k, v in claim.items():
        if k == "client_contact" and (v is None or str(v).lower() == "none" or str(v).strip() == ""):
            continue

            # 💬 Label formatting (turn _ into spaces and capitalize)
        label = k.replace('_', ' ').title() + ":"

        # ✨ Pretty format for loss_type (turn underscores into spaces)
        if k == "loss_type":
            v = str(v).replace("_", " ")

        if k in ["loss_description", "docs_required"]:
            c.drawString(50, y, label)
            y -= 20
            wrapped_lines = textwrap.wrap(str(v), width=90)
            for line in wrapped_lines:
                c.drawString(70, y, line)
                y -= 15
            continue

        # 🧠 Detect the Expected Timeline field and draw it multiline
        if k in ["contact_info", "client_contact", "expected_timeline"]:
            c.drawString(50, y, label)
            y -= 20
            for line in v.split(","):
                c.drawString(70, y, f"- {line.strip()}")
                y -= 20
            continue  # ✅ skip normal one-line drawing

        # everything else stays one-line
        c.drawString(50, y, f"{label} {v}")
        y -= 20
    c.save()

    info_logger.info(f"Generated claim PDF at {pdf_path}")
    return os.path.abspath(pdf_path)
