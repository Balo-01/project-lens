#!/usr/bin/env python3
"""
pdf_to_text.py — Extract and (optionally) clean text from PDFs.

Python  : 3.12+
Requires: pypdf, requests

CLI usage
---------
$ python pdf_to_text.py SOURCE [-o OUTPUT] [--max-pages N] \
      [--size-cap-mb 80] [--no-clean] [--band-lines N]

Examples
--------
$ python pdf_to_text.py ./docs/spec.pdf -o spec.txt
$ python pdf_to_text.py "https://example.com/report.pdf"
"""

from __future__ import annotations

import argparse
import io
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Tuple
from urllib.parse import urlparse

import requests
from pypdf import PdfReader
from pypdf.errors import PdfReadError

# ───────────────────────── exceptions ────────────────────────────────────────

class PDFTextError(Exception):  ...

class InvalidSourceError(PDFTextError):  ...
class NotPDFError(PDFTextError):  ...
class EncryptedPDFError(PDFTextError):  ...
class EmptyTextError(PDFTextError):  ...

# ───────────────────────── download helpers ──────────────────────────────────

_MAX_REDIRECTS: Final = 5

def _is_url(value: str | Path) -> bool:
    if isinstance(value, Path):
        return False
    try:
        return urlparse(value).scheme in {"http", "https"}
    except (TypeError, ValueError):
        return False


def _read_url(url: str, *, size_cap: int, timeout: Tuple[float, float]) -> bytes:
    """Stream a PDF from *url* with a hard cap on total bytes."""
    resp = requests.get(
        url,
        stream=True,
        timeout=timeout,
        headers={"User-Agent": "pdf-to-text/1.0"},
        allow_redirects=True,
    )
    resp.raise_for_status()

    ctype = (resp.headers.get("Content-Type") or "").lower()
    if "pdf" not in ctype and "application/octet-stream" not in ctype and not url.lower().endswith(".pdf"):
        raise NotPDFError(f"URL does not look like a PDF (Content-Type={ctype!r}).")

    buf = io.BytesIO()
    for chunk in resp.iter_content(chunk_size=128 * 1024):
        if not chunk:
            continue
        buf.write(chunk)
        if buf.tell() > size_cap:
            raise PDFTextError(f"Download exceeded size cap of {size_cap // 1024 // 1024} MB.")
    return buf.getvalue()


def read_source_to_bytes(
    source: str | Path,
    *,
    size_cap_mb: int,
    timeout: Tuple[float, float] = (8.0, 20.0),
) -> bytes:
    """Return *source* as bytes, whether it’s a local path or an HTTPS URL."""
    size_cap = size_cap_mb * 1024 * 1024

    if _is_url(source):
        return _read_url(str(source), size_cap=size_cap, timeout=timeout)

    path = Path(source)
    if not path.is_file():
        raise InvalidSourceError(f"Path not found: {path}")
    if path.suffix.lower() != ".pdf":
        raise NotPDFError(f"File does not have .pdf extension: {path.name}")
    if path.stat().st_size > size_cap:
        raise PDFTextError(f"File exceeds size cap of {size_cap_mb} MB.")

    return path.read_bytes()

# ───────────────────────── pypdf extraction ──────────────────────────────────

@dataclass(slots=True)
class PageText:
    page_index: int
    lines: list[str]

def _extract_lines_with_pypdf(pdf_bytes: bytes, *, max_pages: int | None) -> list[PageText]:
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
    except PdfReadError as exc:
        raise NotPDFError("Input is not a valid or readable PDF.") from exc

    if reader.is_encrypted and not reader.decrypt(""):
        raise EncryptedPDFError("PDF is encrypted (password required).")

    total = len(reader.pages)
    limit = total if max_pages is None else min(total, max_pages)

    pages: list[PageText] = []
    for i in range(limit):
        raw = reader.pages[i].extract_text() or ""
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        pages.append(PageText(page_index=i, lines=lines))
    return pages

# ───────────────────────── cleaning pipeline ─────────────────────────────────

# regexes
_PAGE_NUM_RE: Final   = re.compile(r"^\s*(page\s+)?\d+(\s+of\s+\d+)?\s*$", re.IGNORECASE)
_SENTENCE_END: Final  = re.compile(r"[.!?…:;)\]]\s*$")
_HYPH_LB: Final       = re.compile(r"(\w+)-\n(\w+)")
_MULTI_SPACE: Final   = re.compile(r"[ \t]{2,}")
_MULTI_NL: Final      = re.compile(r"\n{3,}")

def _normalize(line: str) -> str:
    """Lower-case, collapse whitespace, strip."""
    return re.sub(r"\s+", " ", line.strip()).casefold()


def _header_footer_candidates(
    pages: list[PageText],
    *,
    band_lines: int = 3,
) -> tuple[Counter[str], Counter[str]]:
    headers, footers = Counter(), Counter()
    for page in pages:
        headers.update(_normalize(x) for x in page.lines[:band_lines])
        footers.update(_normalize(x) for x in page.lines[-band_lines:])
    return headers, footers


def _select_repeated(
    counts: Counter[str],
    total_pages: int,
    *,
    threshold: float = 0.6,
    max_len: int = 120,
) -> set[str]:
    min_hits = max(2, int(total_pages * threshold))
    return {txt for txt, freq in counts.items() if freq >= min_hits and len(txt) <= max_len}


def _is_header_or_footer(
    line: str,
    *,
    is_top: bool,
    is_bottom: bool,
    header_set: set[str],
    footer_set: set[str],
) -> bool:
    norm = _normalize(line)
    if norm in header_set or norm in footer_set:
        return True
    if (is_top or is_bottom) and _PAGE_NUM_RE.match(line):
        return True
    return False

# ── cleaning pipeline ────────────────────────────────────────────────────────

def clean_pages_to_text(
    pages: list[PageText],
    *,
    band_lines: int = 3,      # how many lines at each edge count as a “band”
) -> str:
    """
    Strip headers & footers *as whole bands* and re-flow paragraph text.

    Heuristic:
        1. Learn which **normalised** lines repeat on ≥60 % of pages.
        2. For each page:
           • If ANY line inside top/bottom band belongs to those templates
             (or is a bare page number), DROP THE ENTIRE BAND.
    """
    if not pages:
        return ""

    hdr_c, ftr_c = _header_footer_candidates(pages, band_lines=band_lines)
    header_set = _select_repeated(hdr_c, len(pages))
    footer_set = _select_repeated(ftr_c, len(pages))

    paragraphs: list[str] = []
    buffer: list[str] = []

    for page in pages:
        top_band    = page.lines[:band_lines]
        bottom_band = page.lines[-band_lines:] if page.lines else []

        # --- decide whether to skip the whole band ---------------------------
        drop_top = any(
            _is_header_or_footer(
                ln,
                is_top=True,
                is_bottom=False,
                header_set=header_set,
                footer_set=footer_set,
            )
            for ln in top_band
        )
        drop_bottom = any(
            _is_header_or_footer(
                ln,
                is_top=False,
                is_bottom=True,
                header_set=header_set,
                footer_set=footer_set,
            )
            for ln in bottom_band
        )

        # work through the page, skipping entire bands if flagged
        for idx, raw in enumerate(page.lines):
            if drop_top and idx < band_lines:
                continue
            if drop_bottom and idx >= len(page.lines) - band_lines:
                continue

            line = raw.strip()

            # bullet ⇒ paragraph boundary
            if line.startswith(("-", "•", "◦", "*")):
                if buffer:
                    paragraphs.append(" ".join(buffer))
                    buffer.clear()
                paragraphs.append(line)
                continue

            if buffer and not _SENTENCE_END.search(buffer[-1]):
                buffer[-1] = f"{buffer[-1]} {line}"
            else:
                buffer.append(line)

        if buffer:
            paragraphs.append(" ".join(buffer))
            buffer.clear()

    # -------- final tidy-ups --------------------------------------------------
    text = "\n\n".join(paragraphs)
    text = _HYPH_LB.sub(r"\1\2", text)
    text = _MULTI_SPACE.sub(" ", text)
    text = _MULTI_NL.sub("\n\n", text)
    return text.strip()



# ───────────────────────── public API ────────────────────────────────────────

def extract_text_from_pdf(
    source: str | Path,
    *,
    max_pages: int | None = None,
    size_cap_mb: int = 80,
    clean: bool = True,
    band_lines: int = 3,
) -> str:
    """High-level helper used by CLI and importers alike."""
    pdf_bytes = read_source_to_bytes(source, size_cap_mb=size_cap_mb)
    pages = _extract_lines_with_pypdf(pdf_bytes, max_pages=max_pages)

    if not pages or not any(page.lines for page in pages):
        raise EmptyTextError("No extractable text found (PDF may be scanned).")

    return clean_pages_to_text(pages, band_lines=band_lines) if clean else "\n".join(
        "\n".join(p.lines) for p in pages
    ).strip()

# ───────────────────────── CLI ───────────────────────────────────────────────

def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract and clean text from a PDF (file or URL)."
    )
    parser.add_argument("source", help="Path to .pdf file or an HTTPS URL")
    parser.add_argument("-o", "--output", help="Write result to file; default=stdout")
    parser.add_argument("--max-pages", type=int, help="Only process first N pages")
    parser.add_argument("--size-cap-mb", type=int, default=80, help="Fail if source exceeds this size")
    parser.add_argument("--no-clean", action="store_true", help="Disable cleaning; output raw text")
    parser.add_argument("--band-lines", type=int, default=3, help="Number of lines at each edge to consider as header/footer candidates")
    args = parser.parse_args(argv)

    try:
        text = extract_text_from_pdf(
            args.source,
            max_pages=args.max_pages,
            size_cap_mb=args.size_cap_mb,
            clean=not args.no_clean,
            band_lines=args.band_lines,
        )
    except requests.Timeout:
        print("Error: network timeout while downloading the PDF.", file=sys.stderr)
        return 2
    except requests.HTTPError as exc:
        print(f"HTTP error: {exc}", file=sys.stderr)
        return 2
    except InvalidSourceError as exc:
        print(f"Invalid source: {exc}", file=sys.stderr)
        return 2
    except NotPDFError as exc:
        print(f"Not a PDF: {exc}", file=sys.stderr)
        return 2
    except EncryptedPDFError as exc:
        print(f"Encrypted PDF: {exc}", file=sys.stderr)
        return 3
    except EmptyTextError as exc:
        print(f"{exc}  (Consider OCR if this is a scanned PDF.)", file=sys.stderr)
        return 4
    except Exception as exc:  # pragma: no cover
        print(f"Unexpected error: {exc}", file=sys.stderr)
        return 1

    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(_cli())
