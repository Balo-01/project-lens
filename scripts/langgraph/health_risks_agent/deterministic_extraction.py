from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from .cdc_destination_parser import build_cdc_destination_findings
from .page_text import (
    contains_any_keyword,
    find_matched_keywords,
    make_snippet,
    score_location_relevance,
    split_into_sentences,
)


HEALTH_RISK_KEYWORDS = {
    "disease_outbreak": [
        "outbreak",
        "disease outbreak",
        "infectious disease outbreak",
        "viral outbreak",
        "health emergency",
        "reported cases",
        "confirmed cases",
    ],
    "epidemic": [
        "epidemic",
        "rapid spread",
        "community spread",
        "sustained transmission",
    ],
    "pandemic": [
        "pandemic",
        "global spread",
        "international spread",
    ],
    "vaccination": [
        "vaccination",
        "vaccine",
        "vaccination required",
        "vaccination recommended",
        "immunization",
        "yellow fever vaccine",
        "routine vaccines",
        "recommended vaccines",
    ],
    "travel_health_notice": [
        "travel health notice",
        "travel advisory",
        "health alert",
        "travel warning",
        "avoid travel",
        "practice enhanced precautions",
        "travelers health",
        "travelers' health",
    ],
    "public_health_alert": [
        "public health",
        "health alert",
        "medical advisory",
        "health risk",
        "public health risk",
    ],
    "environmental_health": [
        "air pollution",
        "heat illness",
        "extreme heat",
        "water contamination",
        "foodborne illness",
    ],
}


DISEASE_KEYWORDS = [
    "covid",
    "covid-19",
    "malaria",
    "cholera",
    "yellow fever",
    "measles",
    "zika",
    "dengue",
    "ebola",
    "avian flu",
    "influenza",
    "tuberculosis",
    "polio",
    "mpox",
    "rabies",
    "hepatitis",
    "typhoid",
]


SEVERITY_KEYWORDS = {
    "critical": [
        "state of emergency",
        "public health emergency",
        "health emergency",
        "high mortality",
        "fatal cases",
        "lockdown",
        "avoid all travel",
    ],
    "high": [
        "outbreak",
        "epidemic",
        "pandemic",
        "rapid spread",
        "widespread transmission",
        "travel warning",
        "avoid nonessential travel",
        "level 3",
        "level 4",
    ],
    "medium": [
        "health advisory",
        "vaccination recommended",
        "monitor the situation",
        "enhanced precautions",
        "level 2",
        "recommended vaccines",
    ],
    "low": [
        "general guidance",
        "routine vaccines",
        "standard precautions",
        "level 1",
    ],
}


REFERENCE_SOURCE_ROLES = {"reference", "enrichment"}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def flatten_keywords() -> List[str]:
    all_keywords: List[str] = []

    for category_keywords in HEALTH_RISK_KEYWORDS.values():
        all_keywords.extend(category_keywords)

    all_keywords.extend(DISEASE_KEYWORDS)

    return sorted(set(all_keywords))


ALL_HEALTH_KEYWORDS = flatten_keywords()


def normalize_location_slug(location: str) -> str:
    return (
        str(location or "")
        .strip()
        .lower()
        .replace(",", "")
        .replace(" ", "-")
    )


def is_country_specific_source(
    source: Dict[str, Any],
    arrival_location: str,
) -> bool:
    source_url = str(source.get("url", "")).lower()
    source_name = str(source.get("name", "")).lower()
    location_slug = normalize_location_slug(arrival_location)

    if not location_slug:
        return False

    if source.get("countrySpecific") is True:
        return True

    if source.get("generated") is True and location_slug in source_url:
        return True

    if "cdc travelers health" in source_name and location_slug in source_url:
        return True

    return False


def determine_signal_category(text: str) -> str:
    lowered = text.lower()

    best_category = "unknown"
    best_score = 0

    for category, keywords in HEALTH_RISK_KEYWORDS.items():
        score = sum(
            1
            for keyword in keywords
            if keyword.lower() in lowered
        )

        if score > best_score:
            best_category = category
            best_score = score

    return best_category


def determine_signal_severity(
    text: str,
    source_role: str,
    location_relevance: int,
    country_specific: bool,
) -> str:
    lowered = text.lower()

    for severity, keywords in SEVERITY_KEYWORDS.items():
        if any(keyword.lower() in lowered for keyword in keywords):
            if source_role in REFERENCE_SOURCE_ROLES and severity in {
                "critical",
                "high",
            }:
                return "medium"

            if location_relevance == 0 and not country_specific and severity in {
                "critical",
                "high",
            }:
                return "medium"

            return severity

    if country_specific:
        return "medium"

    if source_role in REFERENCE_SOURCE_ROLES:
        return "low"

    return "unknown"


def extract_disease_mentions(text: str) -> List[str]:
    lowered = text.lower()

    diseases = [
        disease
        for disease in DISEASE_KEYWORDS
        if disease.lower() in lowered
    ]

    return sorted(set(diseases))


def build_signal_title(
    category: str,
    diseases: List[str],
    source_name: str,
    location: str,
    location_relevance: int,
    country_specific: bool,
) -> str:
    readable_category = category.replace("_", " ").title()

    if diseases:
        diseases_text = ", ".join(sorted(set(diseases[:3])))

        if location_relevance > 0 or country_specific:
            return (
                f"{readable_category} signal for {location} "
                f"({diseases_text}) from {source_name}"
            )

        return (
            f"{readable_category} indicator "
            f"({diseases_text}) from {source_name}"
        )

    if location_relevance > 0 or country_specific:
        return f"{readable_category} signal for {location} from {source_name}"

    return f"{readable_category} indicator from {source_name}"


def sentence_is_relevant(sentence: str) -> bool:
    return contains_any_keyword(sentence, ALL_HEALTH_KEYWORDS)


def extract_relevant_sentences(text: str) -> List[str]:
    sentences = split_into_sentences(text)

    return [
        sentence
        for sentence in sentences
        if sentence_is_relevant(sentence)
    ]


def build_evidence(
    source: Dict[str, Any],
    text: str,
    matched_keywords: List[str],
    arrival_location: str,
) -> Dict[str, Any]:
    return {
        "sourceName": source.get("name", ""),
        "sourceUrl": source.get("url", ""),
        "matchedKeywords": matched_keywords,
        "snippet": make_snippet(
            text=text,
            keywords=matched_keywords,
            fallback_location=arrival_location,
        ),
    }


def compute_confidence(
    matched_keywords: List[str],
    diseases: List[str],
    location_relevance: int,
    source_confidence: int,
    source_role: str,
    country_specific: bool,
) -> int:
    score = 0

    score += min(len(matched_keywords) * 8, 35)
    score += min(len(diseases) * 8, 20)

    if location_relevance > 0:
        score += 25
    else:
        score -= 20

    if country_specific:
        score += 25

    score += min(int(source_confidence or 0) // 5, 20)

    if source_role in REFERENCE_SOURCE_ROLES:
        score -= 10

    return max(0, min(score, 100))


def should_return_signal(
    *,
    source_role: str,
    location_relevance: int,
    confidence: int,
    matched_keywords: List[str],
    country_specific: bool,
) -> bool:
    if not matched_keywords:
        return False

    if country_specific:
        return confidence >= 35

    if location_relevance > 0:
        return True

    if source_role in REFERENCE_SOURCE_ROLES:
        return confidence >= 25

    return confidence >= 40


def build_signal_description(
    source_name: str,
    arrival_location: str,
    location_relevance: int,
    source_role: str,
    country_specific: bool,
) -> str:
    if country_specific:
        return (
            f"{source_name} is a destination-specific CDC Travelers Health "
            f"source for {arrival_location}. The extracted content contains "
            f"travel-health, vaccination or disease-prevention indicators "
            f"relevant for this destination."
        )

    if location_relevance > 0:
        return (
            f"{source_name} contains healthcare-related information that "
            f"explicitly references {arrival_location} and may be relevant "
            f"for travel risk evaluation."
        )

    if source_role in REFERENCE_SOURCE_ROLES:
        return (
            f"{source_name} contains general healthcare or travel-health "
            f"guidance that may support manual review for travel to "
            f"{arrival_location}."
        )

    return (
        f"{source_name} contains healthcare-related indicators, but the "
        f"destination was not explicitly identified in the extracted content. "
        f"Treat this as a weak signal for travel to {arrival_location}."
    )


def add_runtime_metadata(
    signals: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    enriched_signals: List[Dict[str, Any]] = []

    for signal in signals:
        enriched_signal = dict(signal)

        enriched_signal.setdefault("detectedAt", utc_now_iso())

        enriched_signal.setdefault(
            "sourceRole",
            enriched_signal.get("sourceRole", "unknown"),
        )

        enriched_signals.append(enriched_signal)

    return enriched_signals


def extract_health_signals_from_cdc_destination_page(
    page: Dict[str, Any],
    arrival_location: str,
) -> List[Dict[str, Any]]:
    source = page.get("source", {})
    text = page.get("content", "")

    if not text:
        return []

    findings = build_cdc_destination_findings(
        source=source,
        text=text,
        arrival_location=arrival_location,
    )

    return add_runtime_metadata(findings)


def extract_health_signals_from_generic_page(
    page: Dict[str, Any],
    arrival_location: str,
    country_code: str | None = None,
) -> List[Dict[str, Any]]:
    source = page.get("source", {})
    text = page.get("content", "")

    if not text:
        return []

    source_role = str(source.get("role", "")).lower()
    country_specific = is_country_specific_source(
        source=source,
        arrival_location=arrival_location,
    )

    relevant_sentences = extract_relevant_sentences(text)

    if not relevant_sentences:
        return []

    joined_text = " ".join(relevant_sentences)

    matched_keywords = find_matched_keywords(
        joined_text,
        ALL_HEALTH_KEYWORDS,
    )

    if not matched_keywords:
        return []

    location_relevance = score_location_relevance(
        text=joined_text,
        location=arrival_location,
        country_code=country_code,
    )

    if country_specific:
        location_relevance = max(location_relevance, 90)

    category = determine_signal_category(joined_text)

    diseases = extract_disease_mentions(joined_text)

    severity = determine_signal_severity(
        text=joined_text,
        source_role=source_role,
        location_relevance=location_relevance,
        country_specific=country_specific,
    )

    confidence = compute_confidence(
        matched_keywords=matched_keywords,
        diseases=diseases,
        location_relevance=location_relevance,
        source_confidence=int(source.get("confidenceScore") or 0),
        source_role=source_role,
        country_specific=country_specific,
    )

    if not should_return_signal(
        source_role=source_role,
        location_relevance=location_relevance,
        confidence=confidence,
        matched_keywords=matched_keywords,
        country_specific=country_specific,
    ):
        return []

    evidence = build_evidence(
        source=source,
        text=joined_text,
        matched_keywords=matched_keywords,
        arrival_location=arrival_location,
    )

    signal = {
        "title": build_signal_title(
            category=category,
            diseases=diseases,
            source_name=source.get("name", "Unknown source"),
            location=arrival_location,
            location_relevance=location_relevance,
            country_specific=country_specific,
        ),
        "description": build_signal_description(
            source_name=source.get("name", "Unknown source"),
            arrival_location=arrival_location,
            location_relevance=location_relevance,
            source_role=source_role,
            country_specific=country_specific,
        ),
        "category": category,
        "severity": severity,
        "location": arrival_location,
        "sourceName": source.get("name", ""),
        "sourceUrl": source.get("url", ""),
        "confidence": confidence,
        "evidence": [evidence],
        "diseases": diseases,
        "matchedKeywords": matched_keywords,
        "locationRelevance": location_relevance,
        "detectedAt": utc_now_iso(),
        "sourceRole": source_role or "unknown",
        "countrySpecific": country_specific,
    }

    return [signal]


def extract_health_signals_from_page(
    page: Dict[str, Any],
    arrival_location: str,
    country_code: str | None = None,
) -> List[Dict[str, Any]]:
    source = page.get("source", {})

    if is_country_specific_source(
        source=source,
        arrival_location=arrival_location,
    ):
        cdc_destination_signals = extract_health_signals_from_cdc_destination_page(
            page=page,
            arrival_location=arrival_location,
        )

        if cdc_destination_signals:
            return cdc_destination_signals

    return extract_health_signals_from_generic_page(
        page=page,
        arrival_location=arrival_location,
        country_code=country_code,
    )


def extract_health_signals(
    fetched_pages: List[Dict[str, Any]],
    arrival_location: str,
    country_code: str | None = None,
) -> List[Dict[str, Any]]:
    signals: List[Dict[str, Any]] = []

    for page in fetched_pages:
        page_signals = extract_health_signals_from_page(
            page=page,
            arrival_location=arrival_location,
            country_code=country_code,
        )

        signals.extend(page_signals)

    return deduplicate_signals(signals)


def deduplicate_signals(
    signals: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    unique_signals: List[Dict[str, Any]] = []

    seen_keys = set()

    for signal in signals:
        key = (
            signal.get("title"),
            signal.get("category"),
            signal.get("sourceUrl"),
            signal.get("location"),
        )

        if key in seen_keys:
            continue

        seen_keys.add(key)
        unique_signals.append(signal)

    severity_rank = {
        "critical": 0,
        "high": 1,
        "medium": 2,
        "low": 3,
        "unknown": 4,
    }

    return sorted(
        unique_signals,
        key=lambda signal: (
            severity_rank.get(signal.get("severity", "unknown"), 99),
            -int(signal.get("locationRelevance") or 0),
            -int(signal.get("confidence") or 0),
            signal.get("title", ""),
        ),
    )


def summarize_extraction_results(
    signals: List[Dict[str, Any]],
) -> Dict[str, Any]:
    severity_breakdown: Dict[str, int] = {}
    category_breakdown: Dict[str, int] = {}
    source_breakdown: Dict[str, int] = {}

    destination_specific = 0
    weak_or_reference = 0
    country_specific = 0
    cdc_destination_parser = 0

    for signal in signals:
        severity = signal.get("severity", "unknown")
        category = signal.get("category", "unknown")
        source_name = signal.get("sourceName", "unknown source")

        severity_breakdown[severity] = (
            severity_breakdown.get(severity, 0) + 1
        )

        category_breakdown[category] = (
            category_breakdown.get(category, 0) + 1
        )

        source_breakdown[source_name] = (
            source_breakdown.get(source_name, 0) + 1
        )

        if signal.get("countrySpecific"):
            country_specific += 1

        if signal.get("cdcDestinationParser"):
            cdc_destination_parser += 1

        if int(signal.get("locationRelevance") or 0) > 0:
            destination_specific += 1
        else:
            weak_or_reference += 1

    return {
        "totalSignals": len(signals),
        "destinationSpecificSignals": destination_specific,
        "countrySpecificSignals": country_specific,
        "cdcDestinationParserSignals": cdc_destination_parser,
        "weakOrReferenceSignals": weak_or_reference,
        "severityBreakdown": severity_breakdown,
        "categoryBreakdown": category_breakdown,
        "sourceBreakdown": source_breakdown,
    }