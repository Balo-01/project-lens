from __future__ import annotations

from typing import Sequence

from .country_tools import (
    agent_country_code,
    continent_label_for_country_code,
    country_name_candidates,
    zone_candidates_for_location,
)
from .schemas import TrustedFuelPriceSource


# Prepare short and useful text for deterministic parsing and LLM fallback.
def prepare_page_text_for_source(
    *,
    source: TrustedFuelPriceSource,
    fetch_url: str,
    raw_page_text: str,
    location_role: str,
    location_value: str,
    location_type: str,
    country_code: str,
) -> str:
    normalized_country_code = agent_country_code(country_code)
    resolved_country_names = country_name_candidates(normalized_country_code)
    resolved_geographic_region = continent_label_for_country_code(normalized_country_code)
    resolved_zone_labels = zone_candidates_for_location(
        country_code=normalized_country_code,
        location_value=location_value,
        location_type=location_type,
    )

    relevant_text = extract_pattern_based_relevant_text(
        raw_page_text=raw_page_text,
        location_value=location_value,
        location_type=location_type,
        country_code=normalized_country_code,
    )
    if not relevant_text:
        return ""

    header_lines = [
        f"Source reference id: {source.sourceReferenceId}",
        f"Source name: {source.sourceName}",
        f"Fetched URL: {fetch_url}",
        f"Location role: {location_role}",
        f"Requested location value: {location_value}",
        f"Requested location type: {location_type}",
        f"Requested country code: {normalized_country_code}",
        f"Resolved country names: {', '.join(resolved_country_names)}",
        f"Resolved geographic region: {resolved_geographic_region or 'unknown'}",
        f"Resolved pricing zones: {', '.join(resolved_zone_labels)}",
        "Relevant extracted source text:",
        relevant_text,
    ]
    return "\n".join(header_lines)


# Keep only text windows that look useful for fuel price extraction.
def extract_pattern_based_relevant_text(
    *,
    raw_page_text: str,
    location_value: str,
    location_type: str,
    country_code: str,
) -> str:
    normalized_country_code = agent_country_code(country_code)
    country_names = country_name_candidates(normalized_country_code)
    continent_label = continent_label_for_country_code(normalized_country_code)
    zone_candidates = zone_candidates_for_location(
        country_code=normalized_country_code,
        location_value=location_value,
        location_type=location_type,
    )
    country_chart_labels = [f"{country_name}*" for country_name in country_names]
    lowered_text = (raw_page_text or "").lower()

    # Use tighter windows when structured extraction already rebuilt the page.
    if "structured price chart rows:" in lowered_text:
        return extract_keyword_windows(
            raw_page_text,
            [
                "Structured price chart rows:",
                *country_names,
                *country_chart_labels,
                location_value,
                "USD/Liter",
                "U.S. Dollar",
            ],
            window_size=320,
            fallback_limit=4000,
        )

    if "regional reference price table ocr:" in lowered_text:
        return extract_keyword_windows(
            raw_page_text,
            [
                "Regional reference price table OCR:",
                *zone_candidates,
                *country_names,
                location_value,
                *([continent_label] if continent_label else []),
                "$/bbl",
                "$/t",
            ],
            window_size=320,
            fallback_limit=4000,
        )

    # Keep broader windows for mixed raw HTML text.
    keywords = [
        *country_names,
        *country_chart_labels,
        normalized_country_code,
        location_value,
        *zone_candidates,
        *([continent_label] if continent_label else []),
        "Current price",
        "USD/Liter",
        "U.S. Dollar",
        "USD per liter",
        "Structured price chart rows:",
        "Regional reference price table OCR:",
        "cts/gal",
        "$/bbl",
        "$/t",
        "The global average jet fuel price",
        "jet fuel price",
        "kerosene",
        "aviation fuel",
    ]

    return extract_keyword_windows(
        raw_page_text,
        keywords,
        window_size=450,
        fallback_limit=5000,
    )


# Keep short text windows around important fuel price keywords.
def extract_keyword_windows(
    raw_page_text: str,
    keywords: Sequence[str],
    *,
    window_size: int = 700,
    fallback_limit: int = 10000,
) -> str:
    normalized_text = raw_page_text or ""
    lowered_text = normalized_text.lower()
    spans: list[tuple[int, int]] = []

    for keyword in keywords:
        normalized_keyword = (keyword or "").strip().lower()
        if not normalized_keyword:
            continue

        start_index = 0
        while True:
            match_index = lowered_text.find(normalized_keyword, start_index)
            if match_index == -1:
                break

            span_start = max(0, match_index - window_size)
            span_end = min(len(normalized_text), match_index + len(normalized_keyword) + window_size)
            spans.append((span_start, span_end))
            start_index = match_index + len(normalized_keyword)

            if len(spans) >= 12:
                break

        if len(spans) >= 12:
            break

    if not spans:
        return normalized_text[:fallback_limit]

    merged_spans: list[tuple[int, int]] = []
    # Merge overlapping windows so the final text stays compact and readable.
    for span_start, span_end in sorted(spans):
        if not merged_spans or span_start > merged_spans[-1][1]:
            merged_spans.append((span_start, span_end))
            continue

        previous_start, previous_end = merged_spans[-1]
        merged_spans[-1] = (previous_start, max(previous_end, span_end))

    snippets = [normalized_text[span_start:span_end].strip() for span_start, span_end in merged_spans]
    filtered_snippets = [snippet for snippet in snippets if snippet]
    return "\n\n".join(filtered_snippets)[:fallback_limit]
