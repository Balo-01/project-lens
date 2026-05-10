from __future__ import annotations

from typing import Any, Dict, List


DEFAULT_FALLBACK_CATEGORY = "public_health_alert"
DEFAULT_FALLBACK_SEVERITY = "unknown"


def build_generic_health_signal(
    *,
    arrival_location: str,
    source: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Build a conservative fallback signal when deterministic extraction
    cannot confidently identify a structured healthcare risk.

    The fallback exists because:
    - some trusted sources are reference-oriented
    - not all pages contain machine-detectable outbreak keywords
    - public health pages may still require analyst review
    """
    source_name = source.get("name", "Unknown source")
    source_url = source.get("url", "")

    return {
        "title": (
            f"Healthcare review recommended for travel to "
            f"{arrival_location}"
        ),
        "description": (
            f"The trusted healthcare source '{source_name}' should "
            f"be reviewed for destination-specific medical guidance, "
            f"travel notices, vaccination recommendations or "
            f"public-health advisories related to travel to "
            f"{arrival_location}."
        ),
        "category": DEFAULT_FALLBACK_CATEGORY,
        "severity": DEFAULT_FALLBACK_SEVERITY,
        "location": arrival_location,
        "sourceName": source_name,
        "sourceUrl": source_url,
        "confidence": 35,
        "evidence": [
            {
                "sourceName": source_name,
                "sourceUrl": source_url,
                "matchedKeywords": [],
                "snippet": (
                    "Fallback signal generated because no deterministic "
                    "health-risk extraction signal was identified."
                ),
            }
        ],
        "fallback": True,
    }


def build_reference_source_signal(
    *,
    arrival_location: str,
    source: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Build lower-confidence enrichment/reference signals.
    """
    source_name = source.get("name", "Unknown source")

    return {
        "title": (
            f"Reference healthcare guidance available from "
            f"{source_name}"
        ),
        "description": (
            f"{source_name} contains healthcare and travel-health "
            f"reference material potentially relevant for "
            f"{arrival_location}."
        ),
        "category": "general_health_guidance",
        "severity": "low",
        "location": arrival_location,
        "sourceName": source_name,
        "sourceUrl": source.get("url", ""),
        "confidence": 25,
        "evidence": [
            {
                "sourceName": source_name,
                "sourceUrl": source.get("url", ""),
                "matchedKeywords": [],
                "snippet": (
                    "Reference-only source included for contextual "
                    "travel-health enrichment."
                ),
            }
        ],
        "fallback": True,
    }


def should_generate_fallback_signal(
    source: Dict[str, Any],
) -> bool:
    """
    Decide whether a source is eligible for fallback signal generation.
    """
    access = str(source.get("access", "")).lower()

    if "paid" in access or "member" in access:
        return False

    return True


def build_ai_fallback_signals(
    *,
    arrival_location: str,
    sources: List[Dict[str, Any]],
    existing_signals: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Build fallback signals when extraction produced weak or empty results.

    Design goals:
    - avoid returning a completely empty health response
    - preserve traceability to trusted healthcare sources
    - avoid generating exaggerated medical claims
    """
    if existing_signals:
        return existing_signals

    fallback_signals: List[Dict[str, Any]] = []

    for source in sources:
        if not should_generate_fallback_signal(source):
            continue

        role = str(source.get("role", "")).lower()

        if role == "reference":
            signal = build_reference_source_signal(
                arrival_location=arrival_location,
                source=source,
            )
        else:
            signal = build_generic_health_signal(
                arrival_location=arrival_location,
                source=source,
            )

        fallback_signals.append(signal)

    return deduplicate_fallback_signals(fallback_signals)


def deduplicate_fallback_signals(
    signals: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Remove duplicate fallback entries.
    """
    unique_signals: List[Dict[str, Any]] = []

    seen = set()

    for signal in signals:
        key = (
            signal.get("title"),
            signal.get("sourceUrl"),
        )

        if key in seen:
            continue

        seen.add(key)
        unique_signals.append(signal)

    return sorted(
        unique_signals,
        key=lambda signal: (
            -int(signal.get("confidence") or 0),
            signal.get("title", ""),
        ),
    )


def summarize_fallback_signals(
    signals: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Build summary metadata for fallback-generated signals.
    """
    fallback_count = len([
        signal
        for signal in signals
        if signal.get("fallback")
    ])

    reference_count = len([
        signal
        for signal in signals
        if signal.get("category") == "general_health_guidance"
    ])

    return {
        "totalFallbackSignals": fallback_count,
        "referenceSignals": reference_count,
    }