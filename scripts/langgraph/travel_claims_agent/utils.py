import os
import smtplib
from email.mime.text import MIMEText
import random
from typing import Dict

from langchain_openai import ChatOpenAI
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from config.config import ModelConfig, TravelAgentConfig

STRICT_LLM = ChatOpenAI(
    model=ModelConfig.MODEL,
    temperature= TravelAgentConfig.STRICT_LLM_TEMPERATURE
)

CREATIVE_LLM = ChatOpenAI(
    model=ModelConfig.MODEL,
    temperature= TravelAgentConfig.QUESTION_LLM_TEMPERATURE
)

CLAIM_JSON = os.path.join(TravelAgentConfig.CLAIMS_DIR, "claims_records.json")


def send_email(session_id: str, confidence: float, interaction_validity: str) -> str:
    """
    Sends an email alert to a random human agent when a fraudulent claim is detected.
    Returns a confirmation message.
    """
    agent_emails = os.getenv("AGENT_EMAILS")
    if not agent_emails:
        return "No agent email addresses configured."

    recipients = [e.strip() for e in agent_emails.split(",") if e.strip()]
    target_email = random.choice(recipients)

    subject = "Revision required – Fraudulent situation detected"
    body = (
        f"Fraudulent interaction detected by ProjectLens chatbot.\n\n"
        f"Session ID: {session_id}\n"
        f"Interaction validity: {interaction_validity}\n"
        f"Confidence score: {confidence}\n\n"
        f"Please review the conversation immediately."
    )

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = os.getenv("EMAIL_USER")
    msg["To"] = target_email

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(os.getenv("EMAIL_USER"), os.getenv("EMAIL_PASS"))
            server.send_message(msg)
        return f"Email sent to {target_email} regarding session {session_id}."
    except Exception as e:
        return f"Failed to send email: {str(e)}"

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
        c.drawString(50, y, f"{k.replace('_', ' ').title()}: {v}")
        y -= 20
        if y < 50:
            c.showPage()
            y = height - 50
    c.save()

    return os.path.abspath(pdf_path)
