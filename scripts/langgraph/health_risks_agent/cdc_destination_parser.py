from __future__ import annotations

import re
from typing import Any, Dict, List


CDC_VACCINE_KEYWORDS = [
    "routine vaccines",
    "covid-19",
    "hepatitis a",
    "hepatitis b",
    "typhoid",
    "cholera",
    "yellow fever",
    "rabies",
    "measles",
    "polio",
    "influenza",
    "japanese encephalitis",
]


CDC_DISEASE_RISK_KEYWORDS = [
    "malaria",
    "dengue",
    "zika",
    "chikungunya",
    "leptospirosis",
    "tuberculosis",
    "mpox",
    "avian flu",
    "ebola",
    "marburg",
]


CDC_RECOMMENDATION_KEYWORDS = [
    "recommended",
    "cdc recommends",
    "all travelers",
    "some travelers",
    "most travelers",
    "required",
    "requirement",
    "avoid",
    "prevent",
    "prevention",
    "protect yourself",
    "take prescription medicine",
    "talk to your doctor",
]


CDC_SECTION_MARKERS = [
    "Vaccines and Medicines",
    "Routine vaccines",
    "Hepatitis A",
    "Hepatitis B",
    "Typhoid",
    "Cholera",
    "Yellow Fever",
    "Rabies",
    "Malaria",
    "Dengue",
    "Measles",
    "Polio",
    "COVID-19",
    "Stay Healthy and Safe",
    "Avoid Bug Bites",
    "Food and Water Standards",
]


NOISE_PHRASES = [
    "skip directly to site content",
    "skip directly to page options",
    "skip directly to a-z link",
    "centers for disease control",
    "privacy policy",
    "exit notification",
    "travelers' health",
    "traveler view",
    "view all travel notices",
    "destinations",
    "learn more about your destination",
    "clinician view",
]


NEGATIVE_OR_LOW_RELEVANCE_PHRASES = [
    "vaccine is not recommended",
    "vaccine is not required",
    "not recommended",
    "not required",
    "not commonly found",
    "there is no longer active",
    "no longer active",
    "information for health care professionals",
    "pre-travel quick guide",
    "think travel vaccine guide",
    "patient counseling",
    "training courses",
    "research and surveillance",
    "frequently asked questions",
    "contact us",
    "where are you going",
    "if you need help finding travel information",
]


GENERIC_REFERENCE_PHRASES = [
    "malaria prevention information, by country",
    "yellow fever vaccine recommendations for",
    "find country-specific advice",
    "learn how to diagnose",
    "cdc yellow book",
    "clinical guidance for healthcare providers",
]


GENERIC_PREVENTION_BLOCK_PHRASES = [
    "post-travel evaluation to rule out viral special pathogen infection",
    "clinical guidance",
    "how most people get sick",
    "avoid bug bites avoid bug bites",
    "avoid animals and areas where they live",
    "avoid sick people",
]


SPECIAL_PATHOGEN_TERMS = {
    "ebola",
    "marburg",
}


LOW_VALUE_RECOMMENDATION_KEYWORDS = {
    "avoid",
    "prevent",
    "prevention",
    "protect yourself",
    "talk to your doctor",
}


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def remove_navigation_noise(text: str) -> str:
    cleaned = normalize_whitespace(text)

    for phrase in NOISE_PHRASES:
        cleaned = re.sub(
            re.escape(phrase),
            " ",
            cleaned,
            flags=re.IGNORECASE,
        )

    return normalize_whitespace(cleaned)


def find_keywords(text: str, keywords: List[str]) -> List[str]:
    lowered = text.lower()

    found = []

    for keyword in keywords:
        if keyword.lower() in lowered:
            found.append(keyword)

    return sorted(set(found))


def contains_any_phrase(text: str, phrases: List[str]) -> bool:
    lowered = text.lower()

    return any(phrase.lower() in lowered for phrase in phrases)


def build_snippet(text: str, max_length: int = 420) -> str:
    cleaned = normalize_whitespace(text)

    if len(cleaned) <= max_length:
        return cleaned

    return cleaned[:max_length].rstrip() + "..."


def is_useful_cdc_block(block: str) -> bool:
    lowered = block.lower()

    if len(block) < 35:
        return False

    if any(noise in lowered for noise in NOISE_PHRASES):
        return False

    useful_terms = (
        CDC_VACCINE_KEYWORDS
        + CDC_DISEASE_RISK_KEYWORDS
        + CDC_RECOMMENDATION_KEYWORDS
    )

    return any(term.lower() in lowered for term in useful_terms)


def extract_section_blocks(text: str) -> List[str]:
    cleaned = remove_navigation_noise(text)

    if not cleaned:
        return []

    marker_pattern = "|".join(re.escape(marker) for marker in CDC_SECTION_MARKERS)

    parts = re.split(
        rf"(?=({marker_pattern})\b)",
        cleaned,
        flags=re.IGNORECASE,
    )

    blocks: List[str] = []
    current = ""

    for part in parts:
        part = normalize_whitespace(part)

        if not part:
            continue

        is_marker = any(
            part.lower() == marker.lower()
            for marker in CDC_SECTION_MARKERS
        )

        if is_marker:
            if current:
                blocks.append(current)
            current = part
        else:
            if current:
                current = f"{current} {part}"
            else:
                current = part

    if current:
        blocks.append(current)

    if not blocks:
        blocks = re.split(r"(?<=[.!?])\s+", cleaned)

    final_blocks = []

    for block in blocks:
        block = normalize_whitespace(block)

        if not is_useful_cdc_block(block):
            continue

        final_blocks.append(block)

    return final_blocks


def contains_destination_recommendation_language(text: str) -> bool:
    lowered = text.lower()

    strong_phrases = [
        "cdc recommends that travelers going to",
        "recommended for travelers",
        "recommended for unvaccinated travelers",
        "vaccine is recommended",
        "required for travelers",
        "country entry requirements",
        "travelers going to certain areas",
        "going to certain areas of",
        "going to",
        "are commonly found in",
        "are sometimes found in",
        "have been reported in humans in",
        "transmission are localized",
    ]

    return any(phrase in lowered for phrase in strong_phrases)


def is_generic_prevention_block(block: str) -> bool:
    lowered = block.lower()

    if not contains_any_phrase(lowered, GENERIC_PREVENTION_BLOCK_PHRASES):
        return False

    if contains_destination_recommendation_language(lowered):
        return False

    return True


def is_low_relevance_block(block: str) -> bool:
    lowered = block.lower()

    if contains_any_phrase(lowered, NEGATIVE_OR_LOW_RELEVANCE_PHRASES):
        return True

    if is_generic_prevention_block(lowered):
        return True

    # Generic CDC reference blocks are useful context but should not become
    # high-confidence destination risks.
    if contains_any_phrase(lowered, GENERIC_REFERENCE_PHRASES):
        if not contains_destination_recommendation_language(lowered):
            return True

    return False


def classify_block(block: str) -> Dict[str, Any]:
    vaccine_keywords = find_keywords(block, CDC_VACCINE_KEYWORDS)
    disease_keywords = find_keywords(block, CDC_DISEASE_RISK_KEYWORDS)
    recommendation_keywords = find_keywords(
        block,
        CDC_RECOMMENDATION_KEYWORDS,
    )

    matched_keywords = sorted(
        set(
            vaccine_keywords
            + disease_keywords
            + recommendation_keywords
        )
    )

    low_relevance = is_low_relevance_block(block)

    if vaccine_keywords:
        category = "vaccination"
    elif disease_keywords:
        category = "disease_outbreak"
    elif recommendation_keywords:
        category = "travel_health_notice"
    else:
        category = "public_health_alert"

    severity = infer_severity(
        block=block,
        vaccine_keywords=vaccine_keywords,
        disease_keywords=disease_keywords,
        recommendation_keywords=recommendation_keywords,
        low_relevance=low_relevance,
    )

    diseases = normalize_diseases_for_block(
        block=block,
        vaccine_keywords=vaccine_keywords,
        disease_keywords=disease_keywords,
        low_relevance=low_relevance,
    )

    matched_keywords = normalize_matched_keywords_for_display(
        matched_keywords=matched_keywords,
        low_relevance=low_relevance,
    )

    return {
        "category": category,
        "severity": severity,
        "vaccineKeywords": vaccine_keywords,
        "diseaseKeywords": disease_keywords,
        "recommendationKeywords": recommendation_keywords,
        "matchedKeywords": matched_keywords,
        "diseases": diseases,
        "lowRelevance": low_relevance,
    }


def normalize_diseases_for_block(
    *,
    block: str,
    vaccine_keywords: List[str],
    disease_keywords: List[str],
    low_relevance: bool,
) -> List[str]:
    diseases = sorted(set(vaccine_keywords + disease_keywords))

    lowered = block.lower()

    # Blocks that mention Ebola/Marburg only inside generic prevention text
    # should not create a high-confidence active outbreak-looking signal.
    if low_relevance or is_generic_prevention_block(lowered):
        diseases = [
            disease
            for disease in diseases
            if disease.lower() not in SPECIAL_PATHOGEN_TERMS
        ]

    return diseases


def normalize_matched_keywords_for_display(
    *,
    matched_keywords: List[str],
    low_relevance: bool,
) -> List[str]:
    if not low_relevance:
        return matched_keywords

    return [
        keyword
        for keyword in matched_keywords
        if keyword.lower() not in LOW_VALUE_RECOMMENDATION_KEYWORDS
    ]


def infer_severity(
    *,
    block: str,
    vaccine_keywords: List[str],
    disease_keywords: List[str],
    recommendation_keywords: List[str],
    low_relevance: bool,
) -> str:
    lowered = block.lower()

    if low_relevance:
        return "low"

    high_risk_terms = {
        "malaria",
        "yellow fever",
        "cholera",
    }

    special_pathogen_terms = {
        "ebola",
        "marburg",
    }

    medium_terms = {
        "rabies",
        "typhoid",
        "hepatitis a",
        "hepatitis b",
        "dengue",
        "zika",
        "japanese encephalitis",
        "leptospirosis",
        "tuberculosis",
    }

    detected_terms = {
        term.lower()
        for term in vaccine_keywords + disease_keywords
    }

    if detected_terms.intersection(high_risk_terms):
        return "high"

    # Ebola/Marburg should be high only when the block looks like a real
    # destination-specific risk statement, not generic prevention guidance.
    if detected_terms.intersection(special_pathogen_terms):
        if contains_destination_recommendation_language(lowered):
            return "high"
        return "medium"

    if detected_terms.intersection(medium_terms):
        return "medium"

    if recommendation_keywords:
        return "low"

    return "unknown"


def build_title(
    category: str,
    diseases: List[str],
    arrival_location: str,
    low_relevance: bool,
) -> str:
    readable_category = category.replace("_", " ").title()

    if diseases:
        topics = ", ".join(diseases[:5])

        if low_relevance:
            return (
                f"{readable_category} reference for "
                f"{arrival_location}: {topics}"
            )

        return f"{readable_category} guidance for {arrival_location}: {topics}"

    if low_relevance:
        return f"{readable_category} reference for {arrival_location}"

    return f"{readable_category} guidance for {arrival_location}"


def compute_cdc_confidence(
    diseases: List[str],
    matched_keywords: List[str],
    category: str,
    low_relevance: bool,
) -> int:
    if low_relevance:
        score = 42
    else:
        score = 78

    score += min(len(diseases) * 4, 16)
    score += min(len(matched_keywords) * 2, 10)

    if category == "vaccination":
        score += 4

    if low_relevance:
        score = min(score, 62)
    else:
        score = min(score, 98)

    return score


def should_skip_block(
    block: str,
    matched_keywords: List[str],
    diseases: List[str],
    low_relevance: bool,
) -> bool:
    lowered = block.lower()

    if not matched_keywords and not diseases:
        return True

    generic_only_keywords = {
        "travelers' health",
        "travelers health",
    }

    if set(keyword.lower() for keyword in matched_keywords).issubset(
        generic_only_keywords
    ):
        return True

    if is_generic_prevention_block(lowered):
        return True

    # Skip CDC reference-only pages for conditions unless there is actual
    # traveler/destination recommendation language.
    if low_relevance and contains_any_phrase(lowered, GENERIC_REFERENCE_PHRASES):
        if not contains_destination_recommendation_language(lowered):
            return True

    negative_phrases = [
        "not recommended",
        "not required",
        "not commonly found",
        "there is no longer active",
        "no longer active",
    ]

    if contains_any_phrase(lowered, negative_phrases):
        # Keep it only if it includes country entry requirement language,
        # because that can still be useful for vaccination rules.
        if "country entry requirements" not in lowered:
            return True

    return False


def merge_similar_findings(findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    merged: Dict[str, Dict[str, Any]] = {}

    for finding in findings:
        diseases = tuple(sorted(finding.get("diseases", [])))
        key = f"{finding.get('category')}::{diseases}"

        if key not in merged:
            merged[key] = finding
            continue

        existing = merged[key]

        existing_keywords = set(existing.get("matchedKeywords", []))
        existing_keywords.update(finding.get("matchedKeywords", []))
        existing["matchedKeywords"] = sorted(existing_keywords)

        existing_diseases = set(existing.get("diseases", []))
        existing_diseases.update(finding.get("diseases", []))
        existing["diseases"] = sorted(existing_diseases)

        existing["confidence"] = max(
            int(existing.get("confidence") or 0),
            int(finding.get("confidence") or 0),
        )

        existing["locationRelevance"] = max(
            int(existing.get("locationRelevance") or 0),
            int(finding.get("locationRelevance") or 0),
        )

        existing_evidence = existing.get("evidence", [])
        finding_evidence = finding.get("evidence", [])

        existing["evidence"] = (existing_evidence + finding_evidence)[:2]

    return list(merged.values())


def build_cdc_destination_findings(
    *,
    source: Dict[str, Any],
    text: str,
    arrival_location: str,
) -> List[Dict[str, Any]]:
    blocks = extract_section_blocks(text)

    findings: List[Dict[str, Any]] = []

    for block in blocks:
        classification = classify_block(block)

        matched_keywords = classification["matchedKeywords"]
        diseases = classification["diseases"]
        low_relevance = classification["lowRelevance"]

        if should_skip_block(
            block=block,
            matched_keywords=matched_keywords,
            diseases=diseases,
            low_relevance=low_relevance,
        ):
            continue

        category = classification["category"]
        severity = classification["severity"]

        confidence = compute_cdc_confidence(
            diseases=diseases,
            matched_keywords=matched_keywords,
            category=category,
            low_relevance=low_relevance,
        )

        finding = {
            "title": build_title(
                category=category,
                diseases=diseases,
                arrival_location=arrival_location,
                low_relevance=low_relevance,
            ),
            "description": build_description(
                source=source,
                arrival_location=arrival_location,
                low_relevance=low_relevance,
            ),
            "category": category,
            "severity": severity,
            "location": arrival_location,
            "sourceName": source.get("name", ""),
            "sourceUrl": source.get("url", ""),
            "confidence": confidence,
            "evidence": [
                {
                    "sourceName": source.get("name", ""),
                    "sourceUrl": source.get("url", ""),
                    "matchedKeywords": matched_keywords,
                    "snippet": build_snippet(block),
                }
            ],
            "diseases": diseases,
            "matchedKeywords": matched_keywords,
            "locationRelevance": 65 if low_relevance else 95,
            "sourceRole": source.get("role", "operational"),
            "countrySpecific": True,
            "cdcDestinationParser": True,
            "lowRelevance": low_relevance,
        }

        findings.append(finding)

    findings = merge_similar_findings(findings)

    return limit_findings(findings)


def build_description(
    source: Dict[str, Any],
    arrival_location: str,
    low_relevance: bool,
) -> str:
    if low_relevance:
        return (
            f"{source.get('name')} contains CDC destination-page reference "
            f"information for {arrival_location}. The extracted text appears "
            f"to be low relevance or negative guidance, so it should be treated "
            f"as contextual evidence rather than a strong health-risk signal."
        )

    return (
        f"{source.get('name')} contains destination-specific CDC "
        f"travel-health guidance for {arrival_location}, including "
        f"vaccination, disease-prevention or health-risk indicators."
    )


def limit_findings(
    findings: List[Dict[str, Any]],
    max_findings: int = 6,
) -> List[Dict[str, Any]]:
    severity_rank = {
        "critical": 0,
        "high": 1,
        "medium": 2,
        "low": 3,
        "unknown": 4,
    }

    return sorted(
        findings,
        key=lambda finding: (
            severity_rank.get(finding.get("severity", "unknown"), 99),
            bool(finding.get("lowRelevance", False)),
            -int(finding.get("confidence") or 0),
            finding.get("title", ""),
        ),
    )[:max_findings]