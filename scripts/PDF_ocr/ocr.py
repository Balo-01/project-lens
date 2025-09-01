#!/usr/bin/env python3
"""
pdf_to_text_pypdf.py — Extract and clean text from PDFs (local path or URL).

Python: 3.12+
Deps:   pypdf, requests
License friendliness: pypdf is BSD-3-Clause (commercial use allowed).

Usage:
    python pdf_to_text_pypdf.py SOURCE [-o OUTPUT] [--max-pages N] [--size-cap-mb 80] [--no-clean]

Examples:
    python pdf_to_text_pypdf.py ./docs/spec.pdf -o spec.txt
    python pdf_to_text_pypdf.py "https://example.com/report.pdf"
"""

from __future__ import annotations

import argparse
import io
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple
from urllib.parse import urlparse

import requests
from pypdf import PdfReader
from pypdf.errors import PdfReadError


# ---------- Exceptions ----------

class PDFTextError(Exception):
    """Base class for extraction errors."""


class InvalidSourceError(PDFTextError):
    pass


class NotPDFError(PDFTextError):
    pass


class EncryptedPDFError(PDFTextError):
    pass


class EmptyTextError(PDFTextError):
    pass


# ---------- Helpers: source → bytes ----------

def _is_url(value: str | Path) -> bool:
    if isinstance(value, Path):
        return False
    try:
        u = urlparse(value)
        return u.scheme in {"http", "https"}
    except Exception:
        return False


def read_source_to_bytes(
    source: str | Path,
    *,
    size_cap_mb: int = 80,
    timeout: Tuple[float, float] = (8.0, 20.0),  # (connect, read)
) -> bytes:
    """Read a local file or HTTP(S) URL into bytes with safety checks."""
    size_cap = size_cap_mb * 1024 * 1024

    if _is_url(source):
        resp = requests.get(str(source), stream=True, timeout=timeout, headers={"User-Agent": "pdf-to-text/1.0"})
        resp.raise_for_status()

        ctype = (resp.headers.get("Content-Type") or "").lower()
        if "pdf" not in ctype and "application/octet-stream" not in ctype and not str(source).lower().endswith(".pdf"):
            raise NotPDFError(f"URL does not look like a PDF (Content-Type={ctype!r}).")

        buf = io.BytesIO()
        downloaded = 0
        for chunk in resp.iter_content(chunk_size=128 * 1024):
            if not chunk:
                continue
            buf.write(chunk)
            downloaded += len(chunk)
            if downloaded > size_cap:
                raise PDFTextError(f"Download exceeded size cap of {size_cap_mb} MB.")
        return buf.getvalue()

    path = Path(source)
    if not path.exists() or not path.is_file():
        raise InvalidSourceError(f"Path not found: {path}")
    if path.suffix.lower() != ".pdf":
        raise NotPDFError(f"File does not have .pdf extension: {path.name}")
    if path.stat().st_size > size_cap:
        raise PDFTextError(f"File exceeds size cap of {size_cap_mb} MB.")

    return path.read_bytes()


# ---------- Extraction (pypdf) ----------

@dataclass
class PageText:
    page_index: int
    lines: list[str]


def _extract_lines_with_pypdf(pdf_bytes: bytes, *, max_pages: int | None = None) -> list[PageText]:
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
    except PdfReadError as e:
        raise NotPDFError("Input is not a valid or readable PDF.") from e

    if reader.is_encrypted:
        # Try empty password (sometimes permission-only encryption allows this)
        try:
            result = reader.decrypt("")  # returns 0 if failed on many versions
        except Exception as e:
            raise EncryptedPDFError("PDF is encrypted (password protected).") from e
        if not result:
            raise EncryptedPDFError("PDF is encrypted (password required).")

    total_pages = len(reader.pages)
    limit = total_pages if max_pages is None else min(total_pages, max_pages)

    pages: list[PageText] = []
    for i in range(limit):
        page = reader.pages[i]
        text = page.extract_text() or ""  # pypdf flattens into a string with line breaks
        # Split into lines and drop empties; strip to stabilize header/footer detection
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        pages.append(PageText(page_index=i, lines=lines))

    return pages


# ---------- Cleaning heuristics ----------

_PAGE_NUM_RE = re.compile(r"^\s*(page\s+)?\d+(\s+of\s+\d+)?\s*$", re.IGNORECASE)
_SENTENCE_END = re.compile(r"[\.?!…:;)\]]$")
_HYPH_LB = re.compile(r"(?<=\w)-\n(?=\w)")
_MULTI_SPACE = re.compile(r"[ \t]+")
_MULTI_NL = re.compile(r"\n{3,}")

def _normalize_line(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()

def _header_footer_candidates(pages: list[PageText], *, band_lines: int = 3) -> tuple[Counter[str], Counter[str]]:
    headers, footers = Counter(), Counter()
    for p in pages:
        top = [_normalize_line(x) for x in p.lines[:band_lines] if x]
        bot = [_normalize_line(x) for x in p.lines[-band_lines:] if x]
        headers.update(top)
        footers.update(bot)
    return headers, footers

def _select_repeated(c: Counter[str], total_pages: int, *, threshold: float = 0.6, max_len: int = 120) -> set[str]:
    need = max(2, int(total_pages * threshold))
    return {k for k, v in c.items() if v >= need and len(k) <= max_len}

def clean_pages_to_text(pages: list[PageText]) -> str:
    if not pages:
        return ""

    headers_c, footers_c = _header_footer_candidates(pages)
    header_set = _select_repeated(headers_c, len(pages))
    footer_set = _select_repeated(footers_c, len(pages))

    def drop_header_footer(line: str, is_top: bool, is_bottom: bool) -> bool:
        n = _normalize_line(line)
        if n in header_set or n in footer_set:
            return True
        if is_bottom and _PAGE_NUM_RE.match(line):
            return True
        return False

    paragraphs: list[str] = []
    current: list[str] = []

    for p in pages:
        filtered_lines: list[str] = []
        for idx, line in enumerate(p.lines):
            is_top = idx < 3
            is_bottom = idx >= max(0, len(p.lines) - 3)
            if drop_header_footer(line, is_top, is_bottom):
                continue
            filtered_lines.append(line)

        for line in filtered_lines:
            # Keep bullets as separate paragraphs
            if line.startswith(("-", "•", "◦", "*")):
                if current:
                    paragraphs.append(" ".join(current).strip())
                    current = []
                paragraphs.append(line.strip())
                continue

            if current:
                prev = current[-1]
                if not _SENTENCE_END.search(prev):
                    current[-1] = prev + " " + line.strip()
                else:
                    current.append(line.strip())
            else:
                current.append(line.strip())

        if current:
            paragraphs.append(" ".join(current).strip())
            current = []

    text = "\n\n".join(p for p in paragraphs if p)
    text = _HYPH_LB.sub("", text)
    text = _MULTI_SPACE.sub(" ", text)
    text = _MULTI_NL.sub("\n\n", text)
    return text.strip()


# ---------- Public API ----------

def extract_text_from_pdf(
    source: str | Path,
    *,
    max_pages: int | None = None,
    size_cap_mb: int = 80,
    clean: bool = True,
) -> str:
    """
    Extract and (optionally) clean text from a PDF at local path or URL.
    Returns a single UTF-8 string suitable for LLM prompts.
    """
    pdf_bytes = read_source_to_bytes(source, size_cap_mb=size_cap_mb)
    pages = _extract_lines_with_pypdf(pdf_bytes, max_pages=max_pages)
    if not pages or sum(len(p.lines) for p in pages) == 0:
        raise EmptyTextError("No extractable text found (PDF may be scanned).")

    if clean:
        return clean_pages_to_text(pages)

    # Raw join (page → lines → text)
    return "\n".join("\n".join(p.lines) for p in pages).strip()


# ---------- CLI ----------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract and clean text from a PDF (path or URL).")
    parser.add_argument("source", help="Path to .pdf file or an HTTPS URL")
    parser.add_argument("-o", "--output", help="Write result to a file; default prints to stdout")
    parser.add_argument("--max-pages", type=int, default=None, help="Only process first N pages")
    parser.add_argument("--size-cap-mb", type=int, default=80, help="Fail if source exceeds this size")
    parser.add_argument("--no-clean", action="store_true", help="Disable cleaning; output raw text")
    args = parser.parse_args(argv)

    try:
        text = extract_text_from_pdf(
            args.source,
            max_pages=args.max_pages,
            size_cap_mb=args.size_cap_mb,
            clean=not args.no_clean,
        )
    except requests.Timeout:
        print("Error: Network timeout while downloading the PDF.", file=sys.stderr)
        return 2
    except requests.HTTPError as e:
        print(f"HTTP error: {e}", file=sys.stderr)
        return 2
    except InvalidSourceError as e:
        print(f"Invalid source: {e}", file=sys.stderr)
        return 2
    except NotPDFError as e:
        print(f"Not a PDF: {e}", file=sys.stderr)
        return 2
    except EncryptedPDFError as e:
        print(f"Encrypted PDF: {e}", file=sys.stderr)
        return 3
    except EmptyTextError as e:
        print(f"{e} Consider OCR if this is a scanned PDF.", file=sys.stderr)
        return 4
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1

    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
