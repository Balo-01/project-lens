from __future__ import annotations

import html
import re
from typing import Iterable, List, Optional


_SCRIPT_RE = re.compile(
    r"<script\b[^<]*(?:(?!</script>)<[^<]*)*</script>",
    re.IGNORECASE,
)
_STYLE_RE = re.compile(
    r"<style\b[^<]*(?:(?!</style>)<[^<]*)*</style>",
    re.IGNORECASE,
)
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


HTML_BLOCK_TAGS = [
    "p",
    "div",
    "section",
    "article",
    "header",
    "footer",
    "main",
    "aside",
    "li",
    "ul",
    "ol",
    "table",
    "tr",
    "td",
    "th",
    "br",
    "h1",
    "h2",
    "h3",
    "h4",
]


NOISY_TEXT_FRAGMENTS = [
    "skip directly to site content",
    "skip directly to page options",
    "skip directly to a-z link",
    "skip directly to search",
    "cdc twenty four seven",
    "centers for disease control and prevention",
    "privacy policy",
    "accessibility",
    "external link",
    "exit notification",
    "facebook",
    "twitter",
    "instagram",
    "linkedin",
    "youtube",
]


def normalize_whitespace(text: str) -> str:
    if not text:
        return ""

    text = str(text)
    text = text.replace("\x00", " ")
    text = text.replace("\ufeff", " ")
    text = text.replace("\u200b", " ")
    text = text.replace("&nbsp;", " ")
    text = _WHITESPACE_RE.sub(" ", text)

    return text.strip()


def add_spaces_around_block_tags(raw_html: str) -> str:
    text = raw_html

    for tag in HTML_BLOCK_TAGS:
        text = re.sub(
            rf"</?{tag}\b[^>]*>",
            " . ",
            text,
            flags=re.IGNORECASE,
        )

    return text


def strip_html(raw_html: str) -> str:
    if not raw_html:
        return ""

    text = _SCRIPT_RE.sub(" ", raw_html)
    text = _STYLE_RE.sub(" ", text)
    text = _COMMENT_RE.sub(" ", text)

    text = add_spaces_around_block_tags(text)

    text = _TAG_RE.sub(" ", text)
    text = html.unescape(text)
    text = normalize_whitespace(text)

    return text


def remove_repeated_noise(text: str) -> str:
    if not text:
        return ""

    cleaned = text

    for fragment in NOISY_TEXT_FRAGMENTS:
        cleaned = re.sub(
            re.escape(fragment),
            " ",
            cleaned,
            flags=re.IGNORECASE,
        )

    cleaned = re.sub(r"(?:\.\s*){2,}", ". ", cleaned)
    cleaned = normalize_whitespace(cleaned)

    return cleaned


def truncate_text(text: str, max_chars: int = 80_000) -> str:
    if not text:
        return ""

    if len(text) <= max_chars:
        return text

    return text[:max_chars].rsplit(" ", 1)[0].strip()


def looks_like_html(raw_content: str) -> bool:
    lowered = raw_content.lower()

    return (
        "<html" in lowered
        or "<body" in lowered
        or "</div>" in lowered
        or "</p>" in lowered
        or "<script" in lowered
    )


def clean_page_text(
    raw_content: str,
    max_chars: int = 80_000,
) -> str:
    if not raw_content:
        return ""

    if looks_like_html(raw_content):
        text = strip_html(raw_content)
    else:
        text = normalize_whitespace(html.unescape(raw_content))

    text = remove_repeated_noise(text)

    return truncate_text(text, max_chars=max_chars)


def split_into_sentences(text: str) -> List[str]:
    cleaned = normalize_whitespace(text)

    if not cleaned:
        return []

    parts = _SENTENCE_SPLIT_RE.split(cleaned)

    sentences = []

    for part in parts:
        sentence = normalize_whitespace(part)

        if not sentence:
            continue

        if len(sentence) < 8:
            continue

        sentences.append(sentence)

    return sentences


def contains_any_keyword(text: str, keywords: Iterable[str]) -> bool:
    lowered_text = text.lower()

    return any(
        keyword.lower() in lowered_text
        for keyword in keywords
        if keyword
    )


def find_matched_keywords(text: str, keywords: Iterable[str]) -> List[str]:
    lowered_text = text.lower()
    matched: List[str] = []

    for keyword in keywords:
        normalized_keyword = str(keyword or "").lower().strip()

        if normalized_keyword and normalized_keyword in lowered_text:
            matched.append(str(keyword))

    return list(dict.fromkeys(matched))


def make_snippet(
    text: str,
    keywords: Iterable[str],
    fallback_location: Optional[str] = None,
    max_chars: int = 360,
) -> Optional[str]:
    if not text:
        return None

    normalized_text = normalize_whitespace(text)
    lowered_text = normalized_text.lower()

    search_terms = [
        keyword.lower()
        for keyword in keywords
        if keyword
    ]

    if fallback_location:
        search_terms.insert(0, fallback_location.lower())

    match_index = -1

    for term in search_terms:
        match_index = lowered_text.find(term)

        if match_index >= 0:
            break

    if match_index >= 0:
        start = max(0, match_index - max_chars // 2)
        end = min(len(normalized_text), match_index + max_chars // 2)

        snippet = normalized_text[start:end].strip()

        if start > 0:
            snippet = f"...{snippet}"

        if end < len(normalized_text):
            snippet = f"{snippet}..."

        return snippet

    sentences = split_into_sentences(normalized_text)

    if not sentences:
        return normalized_text[:max_chars].strip()

    return sentences[0][:max_chars].strip()


def score_location_relevance(
    text: str,
    location: str,
    country_code: Optional[str] = None,
) -> int:
    if not text or not location:
        return 0

    lowered_text = text.lower()
    lowered_location = location.lower()

    score = 0

    if lowered_location in lowered_text:
        score += 75

    location_words = [
        word
        for word in lowered_location.split()
        if len(word) > 3
    ]

    if location_words and all(word in lowered_text for word in location_words):
        score += 15

    if country_code and country_code.lower() in lowered_text:
        score += 20

    return min(score, 100)


def compact_text_lines(lines: Iterable[str]) -> str:
    return normalize_whitespace(
        " ".join(line.strip() for line in lines if line)
    )