from pathlib import Path
from typing import Optional, Sequence
from utils.pdf_to_text import extract_text_from_pdf

CORPUS_START = """

=== POLICY/FAQ CORPUS ===

"""

RULES = """

=== RULES ===

Follow these rules STRICTLY:
- Respect thoroughly your persona, tone and domain.
- Supported queries ONLY: product overviews, coverage definitions, product comparisons and claims basics.
- Use ONLY the POLICY/FAQ CORPUS text for facts, NEVER invent information or provide information out of the corpus.
- (NEVER SKIP) After every claim you make, ALWAYS EXPLICITLY tell from which paragraphs (paragraphs are found in the corpus' table of contents) does the information come from.
- (NEVER SKIP) After you cite something from the corpus and tell the user the paragraphs you cited from , end the answer with: "Disclaimer: General info only, not a binding coverage decision."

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
    return f"{CORPUS_START}{corpus}{RULES}\n"
