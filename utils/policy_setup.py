from pathlib import Path
from typing import Optional, Sequence

try:
    from utils.pdf_to_text import extract_text_from_pdf
    tool_guard = True
except Exception:
    tool_guard = False # if the tool is unavailable, fallback to static text

RULES = """

Follow these rules STRICTLY:
- Supported queries ONLY: product overviews, coverage definitions, product comparisons and claims basics.
- Use ONLY the POLICY/FAQ CORPUS text below for facts and do NOT invent information.
- EXPLICITLY Cite supporting headings in square brackets after key claims, using the document’s own headings, for example: [Household Insurance Wording – Coverage], [Car Insurance Wording – Claims Process], [Travel Insurance Wording – Exclusions].
- After EVERY citing you provide, tell where you cited from and end the answer with: "Disclaimer: General info only, not a binding coverage decision."
- Keep applying the active persona tone (Policyholder, Prospect, or Broker) as already set in the conversation.

=== POLICY/FAQ CORPUS ===

"""

FALLBACK = """

Table of Contents

1. Household Insurance Wording
 1.1 Coverage
 1.2 Exclusions
 1.3 Limits & Deductibles
 1.4 Optional Add-ons
 1.5 Claims Process
 1.6 General Conditions
2. Car Insurance Wording
 2.1 Coverage
 2.2 Exclusions
 2.3 Limits & Deductibles
 2.4 Optional Add-ons
 2.5 Claims Process
 2.6 General Conditions
3. Travel Insurance Wording
 3.1 Coverage
 3.2 Exclusions
 3.3 Limits & Deductibles
 3.4 Optional Add-ons
 3.5 Claims Process
 3.6 General Conditions
4. Frequently Asked Questions (FAQ)
----------------------------------
1. Household Insurance Wording
----------------------------------
Coverage:
- Buildings: structural damage from fire, storm, flood, earthquake.
- Contents: theft with forced entry, water damage, accidental fire.
- Liability: personal liability up to 100,000 RON.
Exclusions:
- Wear and tear, poor maintenance, deliberate damage.
- War, terrorism, nuclear risks.
Limits & Deductibles:
- Buildings: up to sum insured, deductible 500 RON.
- Contents: 50,000 RON limit, 500 RON deductible.
Optional Add-ons:
- Accidental damage to contents.
- Jewelry and valuables over 5,000 RON.
Claims Process:
- Notify insurer within 48 hours.
- Provide ID, policy copy, photos, repair estimates.
- Assessment in 5 business days.
General Conditions:
- Duty of disclosure at application.
- Cancellation by insured: 14-day cooling-off.
----------------------------------
2. Car Insurance Wording
----------------------------------
Coverage:
- Comprehensive: collision, theft, vandalism, natural disasters.
- Windscreen: 2,000 RON limit per event, max 1 claim/year.
- Third Party Liability: as per Romanian law.
Exclusions:
- Driving under influence, racing, deliberate damage.
- Wear and tear, mechanical breakdown.
Limits & Deductibles:
- Deductible: 600 RON for standard claims.
- TP Liability: statutory limits only.
Optional Add-ons:
- Roadside assistance in Romania/EU.
- Replacement car during repairs.
Claims Process:
- Notify police if theft or serious accident.
- Submit documents: ID, policy, police report, photos.
- Initial review within 3 days.
General Conditions:
- Premium must be paid in full before coverage applies.
- Policy renews annually, subject to acceptance.
----------------------------------
3. Travel Insurance Wording
----------------------------------
Coverage:
- Medical expenses abroad (emergency only).
- Trip cancellation for illness, injury, severe weather.
- Baggage theft/loss with report.
Exclusions:
- Pre-existing conditions not declared.
- Pandemics unless explicitly included.
- Extreme sports unless add-on purchased.
Limits & Deductibles:
- Medical: up to 50,000 EUR.
- Cancellation: up to 5,000 EUR.
- Baggage: 1,500 EUR, single item limit 500 EUR.
Optional Add-ons:
- Extreme sports coverage.
- Annual multi-trip option.
Claims Process:
- Notify within 7 days of incident.
- Submit ID, policy, receipts, medical reports.
- Decision within 10 business days after docs received.
General Conditions:
- Policy valid only for trips starting from Romania.
- Coverage excludes travel against government advice.
----------------------------------
4. Frequently Asked Questions (FAQ)
----------------------------------
General:
Q: What is insurance?
A: A contract that protects you against financial loss from unexpected events.
Q: What is a deductible or excess?
A: The fixed amount you pay per claim before insurance pays the rest.
Household:
Q: Are floods covered?
A: Yes, under Buildings and Contents coverage, subject to limits.
Q: Are tenants covered?
A: No, only the insured owner’s property unless specifically extended.
Car:
Q: Is roadside assistance included?
A: Yes, if purchased as an optional add-on.
Q: Does it cover business use?
A: No, unless business use is declared and endorsed.
Travel:
Q: Are pandemics covered?
A: No, unless explicitly stated in the policy terms.
Q: Does it cover lost passport?
A: Yes, reasonable expenses for replacement are covered with proof.
Claims:
Q: How long does it take to process a claim?
A: Car: 3 days for initial review. Household: 5 days. Travel: 10 days after documents.
Q: What if documents are missing?
A: The insurer will request additional documents and may delay the decision.
Q: Can I appeal a rejected claim?
A: Yes, appeals can be made in writing within 30 days of rejection.
----------------------------------
Disclaimer:
This document provides general information. For binding terms, refer to the official policy schedule and conditions. ProjectLens does not provide binding coverage decisions.
"""

def policy_prompt_builder(
    pdf_paths: Sequence[str | Path],
    max_pages: Optional[int] = None,
    size_cap_mb: int = 80,
    clean: bool = True,
    band_lines: int = 3,
) -> str:
    """
    Simple corpus builder:
      - If the PDF extraction tool is unavailable, return a static fallback prompt
      - Extract all the PDF files from the list as one string
      - Prepend a compact rules block that instructs heading-based citations
      - Return a single string to append to your existing system prompt
    """
    if not tool_guard:
        return f"{RULES}{FALLBACK}\n"
    parts = []
    for path in pdf_paths:
        text = extract_text_from_pdf(
            source=str(path),
            max_pages=max_pages,
            size_cap_mb=size_cap_mb,
            clean=clean,
            band_lines=band_lines,
        )
        parts.append(text)
    corpus = "\n".join(parts)
    return f"{RULES}{corpus}\n"