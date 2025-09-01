#!/usr/bin/env python3
"""
ocr.py — Extract and clean text from PDFs (local path or URL).

Python: 3.12+
Deps:   pymupdf, requests

Usage:
    python ocr.py SOURCE [-o OUTPUT] [--max-pages N] [--size-cap-mb 80] [--no-clean]

Example:
    python ocr.py ./docs/spec.pdf -o spec.txt
    python ocr.py https://example.com/report.pdf

Design notes:
- Fast path with PyMuPDF blocks for better structure.
- Heuristic header/footer removal (repeated lines across pages).
- Safe networking: timeouts + size cap + basic content-type check.
"""

from __future__ import annotations

import argparse
import io
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Tuple
from urllib.parse import urlparse

import fitz  # PyMuPDF
import requests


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


# ---------- I/O: read source into bytes ----------

def _is_url(s: str | Path) -> bool:
    if isinstance(s, Path):
        return False
    try:
        u = urlparse(s)
        return u.scheme in {"http", "https"}
    except Exception:
        return False


def read_source_to_bytes(
    source: str | Path,
    *,
    size_cap_mb: int = 80,
    timeout: Tuple[float, float] = (8.0, 20.0),  # (connect, read)
) -> bytes:
    """
    Read local path or HTTP(S) URL to bytes with safeguards.
    """
    size_cap = size_cap_mb * 1024 * 1024

    if _is_url(source):
        resp = requests.get(str(source), stream=True, timeout=timeout, headers={"User-Agent": "pdf-to-text/1.0"})
        resp.raise_for_status()

        # Light content-type check (some servers send octet-stream)
        ctype = resp.headers.get("Content-Type", "").lower()
        if "pdf" not in ctype and "application/octet-stream" not in ctype:
            # Not fatal; we'll still accept if extension ends with .pdf
            if not str(source).lower().endswith(".pdf"):
                raise NotPDFError(f"URL does not look like a PDF (Content-Type={ctype!r}).")

        buf = io.BytesIO()
        downloaded = 0
        for chunk in resp.iter_content(chunk_size=1024 * 128):
            if not chunk:
                continue
            buf.write(chunk)
            downloaded += len(chunk)
            if downloaded > size_cap:
                raise PDFTextError(f"Download exceeded size cap of {size_cap_mb} MB.")
        return buf.getvalue()

    # Local file path
    path = Path(source)
    if not path.exists() or not path.is_file():
        raise InvalidSourceError(f"Path not found: {path}")

    if path.suffix.lower() != ".pdf":
        raise NotPDFError(f"File does not have .pdf extension: {path.name}")

    if path.stat().st_size > size_cap:
        raise PDFTextError(f"File exceeds size cap of {size_cap_mb} MB.")

    return path.read_bytes()


# ---------- Extraction with PyMuPDF ----------

@dataclass
class PageText:
    page_index: int
    lines: List[str]  # ordered lines as seen on the page


def _extract_lines_with_pymupdf(pdf_bytes: bytes, *, max_pages: int | None = None) -> List[PageText]:
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except fitz.FileDataError as e:  # bad data / not a PDF
        raise NotPDFError("Input is not a valid PDF.") from e

    if doc.is_encrypted:
        # Try without password; PyMuPDF sometimes allows access if only permission-encrypted
        if not doc.authenticate(""):
            raise EncryptedPDFError("PDF is encrypted (password protected).")

    page_texts: List[PageText] = []
    page_count = doc.page_count if max_pages is None else min(doc.page_count, max_pages)

    for i in range(page_count):
        page = doc.load_page(i)

        # Prefer block-based extraction for better ordering
        blocks = page.get_text("blocks")  # list[tuple]; index 4 is text
        # Sort by top-left position
        blocks.sort(key=lambda b: (round(b[1], 1), round(b[0], 1)))  # (y0, x0)

        lines: List[str] = []
        for b in blocks:
            text = b[4] if len(b) > 4 else ""
            if not text:
                continue
            # Normalize newlines inside block to single-line chunks first
            for raw_line in text.splitlines():
                l = raw_line.strip()
                if l:
                    lines.append(l)

        page_texts.append(PageText(page_index=i, lines=lines))

    doc.close()
    return page_texts


# ---------- Cleaning heuristics ----------

_PAGE_NUM_RE = re.compile(r"^\s*(page\s+)?\d+(\s+of\s+\d+)?\s*$", re.IGNORECASE)

def _normalize(s: str) -> str:
    # Keep alnum + basic punct for header/footer comparison
    t = re.sub(r"\s+", " ", s).strip()
    return t

def _header_footer_candidates(pages: List[PageText], *, band_lines: int = 3) -> Tuple[Counter[str], Counter[str]]:
    headers = Counter()
    footers = Counter()
    for p in pages:
        top = [_normalize(x) for x in p.lines[:band_lines] if x.strip()]
        bot = [_normalize(x) for x in p.lines[-band_lines:] if x.strip()]
        headers.update(top)
        footers.update(bot)
    return headers, footers

def _select_repeated(c: Counter[str], total_pages: int, *, threshold: float = 0.6, max_len: int = 120) -> set[str]:
    need = max(2, int(total_pages * threshold))
    return {
        k for k, v in c.items()
        if v >= need and len(k) <= max_len
    }

_SENTENCE_END = re.compile(r"[\.?!…:;)\]]$")
_HYPH_LB = re.compile(r"(?<=\w)-\n(?=\w)")  # hyphen at linebreak
_MULTI_SPACE = re.compile(r"[ \t]+")
_MULTI_NL = re.compile(r"\n{3,}")

def clean_pages_to_text(pages: List[PageText]) -> str:
    if not pages:
        return ""

    headers_c, footers_c = _header_footer_candidates(pages)
    header_set = _select_repeated(headers_c, len(pages))
    footer_set = _select_repeated(footers_c, len(pages))

    def drop_header_footer(line: str, is_top: bool, is_bottom: bool) -> bool:
        n = _normalize(line)
        if n in header_set or n in footer_set:
            return True
        if is_bottom and _PAGE_NUM_RE.match(line):
            return True
        return False

    paragraphs: List[str] = []
    current: List[str] = []

    for p in pages:
        page_lines = []
        for idx, line in enumerate(p.lines):
            is_top = idx < 3
            is_bottom = idx >= max(0, len(p.lines) - 3)
            if drop_header_footer(line, is_top, is_bottom):
                continue
            page_lines.append(line)

        for line in page_lines:
            # new paragraph markers (bullets / headers)
            if line.startswith(("-", "•", "◦", "*")):
                # flush current paragraph
                if current:
                    paragraphs.append(" ".join(current).strip())
                    current = []
                paragraphs.append(line.strip())
                continue

            if current:
                prev = current[-1]
                # join if previous didn't end a sentence
                if not _SENTENCE_END.search(prev):
                    current[-1] = prev + " " + line.strip()
                else:
                    current.append(line.strip())
            else:
                current.append(line.strip())

        # page boundary -> prefer paragraph break
        if current:
            paragraphs.append(" ".join(current).strip())
            current = []

    text = "\n\n".join(p for p in paragraphs if p)

    # Post fixes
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
    """
    pdf_bytes = read_source_to_bytes(source, size_cap_mb=size_cap_mb)
    pages = _extract_lines_with_pymupdf(pdf_bytes, max_pages=max_pages)
    if not pages or sum(len(p.lines) for p in pages) == 0:
        raise EmptyTextError("No extractable text found (PDF may be scanned).")

    raw_text = "\n".join("\n".join(p.lines) for p in pages)
    return clean_pages_to_text(pages) if clean else raw_text.strip()


# ---------- CLI ----------

def main(argv: List[str] | None = None) -> int:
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
        print(f"{e} Consider enabling OCR in your pipeline.", file=sys.stderr)
        return 4
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1

    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        # Print to stdout safely
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
