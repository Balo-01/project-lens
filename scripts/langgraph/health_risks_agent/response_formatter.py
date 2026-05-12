from __future__ import annotations

from typing import Any, Dict, List


GENERIC_TOPICS = {
    "travelers' health",
    "travelers health",
    "public health",
    "health risk",
    "travel health notice",
    "avoid",
    "prevent",
    "prevention",
    "recommended",
    "required",
    "requirement",
    "all travelers",
    "some travelers",
    "most travelers",
    "cdc recommends",
    "talk to your doctor",
    "take prescription medicine",
    "protect yourself",
    "practice enhanced precautions",
    "avoid travel",
    "disease outbreak",
    "outbreak",
    "heat illness",
}


MIN_DESTINATION_RELEVANCE_FOR_DISPLAY = 60


def humanize_category(category: str) -> str:
    category_map = {
        "disease_outbreak": "Disease / outbreak signal",
        "epidemic": "Epidemic risk",
        "pandemic": "Pandemic-related risk",
        "vaccination": "Vaccination guidance",
        "travel_health_notice": "Travel health notice",
        "public_health_alert": "Public health alert",
        "environmental_health": "Environmental health risk",
        "general_health_guidance": "General health guidance",
        "unknown": "Health-related signal",
    }

    return category_map.get(category or "unknown", category.replace("_", " ").title())


def humanize_severity(severity: str) -> str:
    severity_map = {
        "critical": "critical",
        "high": "high",
        "medium": "medium",
        "low": "low",
        "unknown": "not clearly determined",
    }

    return severity_map.get(severity or "unknown", "not clearly determined")


def clean_topic(topic: str) -> str:
    return str(topic or "").strip().lower()


def is_useful_topic(topic: str) -> bool:
    normalized = clean_topic(topic)

    if not normalized:
        return False

    return normalized not in GENERIC_TOPICS


def get_strong_destination_signals(
    signals: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    return [
        signal
        for signal in signals
        if int(signal.get("locationRelevance") or 0) >= MIN_DESTINATION_RELEVANCE_FOR_DISPLAY
        or signal.get("countrySpecific")
        or signal.get("cdcDestinationParser")
    ]


def get_reference_or_weak_signals(
    signals: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    return [
        signal
        for signal in signals
        if signal not in get_strong_destination_signals(signals)
    ]


def extract_detected_topics(signals: List[Dict[str, Any]]) -> List[str]:
    topics: List[str] = []

    strong_signals = get_strong_destination_signals(signals)

    # Prefer destination-specific topics. This prevents global/reference feeds
    # from polluting the top-level topic list for low-risk destinations.
    source_signals = strong_signals if strong_signals else signals

    for signal in source_signals:
        if int(signal.get("locationRelevance") or 0) == 0 and not signal.get("countrySpecific"):
            continue

        for disease in signal.get("diseases", []):
            normalized = clean_topic(disease)

            if is_useful_topic(normalized) and normalized not in topics:
                topics.append(normalized)

        for keyword in signal.get("matchedKeywords", []):
            normalized = clean_topic(keyword)

            if is_useful_topic(normalized) and normalized not in topics:
                topics.append(normalized)

        for evidence in signal.get("evidence", []):
            for keyword in evidence.get("matchedKeywords", []):
                normalized = clean_topic(keyword)

                if is_useful_topic(normalized) and normalized not in topics:
                    topics.append(normalized)

    return topics


def format_source_list(response: Dict[str, Any]) -> List[str]:
    sources = response.get("sourcesUsed", [])

    formatted_sources = []

    for source in sources:
        name = source.get("name")
        url = source.get("url")
        coverage = source.get("coverage")

        label = name

        if coverage:
            label = f"{label} ({coverage})"

        if name and url:
            formatted_sources.append(f"{label}: {url}")
        elif name:
            formatted_sources.append(label)

    return formatted_sources


def build_plain_language_status(
    location: str,
    signals: List[Dict[str, Any]],
) -> List[str]:
    lines = []

    destination_specific = get_strong_destination_signals(signals)
    weak_or_reference = get_reference_or_weak_signals(signals)

    if destination_specific:
        lines.append(
            f"For {location}, I found destination-specific health guidance "
            "from trusted healthcare sources."
        )
        return lines

    if weak_or_reference:
        lines.append(
            f"For {location}, I did not identify a strong destination-specific "
            "health alert from the configured sources."
        )
        lines.append(
            "However, the sources contain general travel-health or public-health "
            "information that may still support manual review."
        )
        return lines

    lines.append(
        f"I did not find healthcare risk signals for {location} from the "
        "configured trusted sources."
    )

    return lines


def split_signals_by_category(
    signals: List[Dict[str, Any]],
) -> Dict[str, List[Dict[str, Any]]]:
    grouped: Dict[str, List[Dict[str, Any]]] = {
        "vaccination": [],
        "disease": [],
        "travel_notice": [],
        "other": [],
    }

    for signal in signals:
        category = signal.get("category")

        if category == "vaccination":
            grouped["vaccination"].append(signal)
        elif category in {"disease_outbreak", "epidemic", "pandemic"}:
            grouped["disease"].append(signal)
        elif category == "travel_health_notice":
            grouped["travel_notice"].append(signal)
        else:
            grouped["other"].append(signal)

    return grouped


def format_signal_summary(
    signal: Dict[str, Any],
    index: int,
) -> List[str]:
    lines = []

    category = humanize_category(signal.get("category", "unknown"))
    severity = humanize_severity(signal.get("severity", "unknown"))
    confidence = int(signal.get("confidence") or 0)
    source = signal.get("sourceName", "unknown source")
    location_relevance = int(signal.get("locationRelevance") or 0)
    source_role = signal.get("sourceRole", "unknown")

    diseases = [
        item for item in signal.get("diseases", [])
        if is_useful_topic(item)
    ]

    matched_keywords = [
        item for item in signal.get("matchedKeywords", [])
        if is_useful_topic(item)
    ]

    evidence = signal.get("evidence", [])

    lines.append(f"{index}. {category}")

    if diseases:
        lines.append(f"   Health topics: {', '.join(diseases[:8])}")

    if matched_keywords:
        lines.append(f"   Matched indicators: {', '.join(matched_keywords[:10])}")

    lines.append(f"   Severity: {severity}")
    lines.append(f"   Confidence: {confidence}/100")
    lines.append(f"   Destination relevance: {location_relevance}/100")
    lines.append(f"   Source: {source}")
    lines.append(f"   Source role: {source_role}")

    if signal.get("countrySpecific"):
        lines.append("   Source type: destination-specific")

    if signal.get("cdcDestinationParser"):
        lines.append("   Parser: CDC destination parser")

    if signal.get("lowRelevance"):
        lines.append("   Note: contextual / low-relevance guidance")

    if evidence:
        snippet = evidence[0].get("snippet")

        if snippet:
            clean_snippet = snippet.replace("\n", " ").strip()
            lines.append(f"   Evidence snippet: {clean_snippet}")

    return lines


def format_grouped_destination_findings(
    signals: List[Dict[str, Any]],
) -> List[str]:
    lines: List[str] = []

    grouped = split_signals_by_category(signals)

    if grouped["vaccination"]:
        lines.append("Vaccination-related findings:")
        for index, signal in enumerate(grouped["vaccination"], start=1):
            lines.extend(format_signal_summary(signal, index))
            lines.append("")

    if grouped["disease"]:
        lines.append("Disease / outbreak-related findings:")
        for index, signal in enumerate(grouped["disease"], start=1):
            lines.extend(format_signal_summary(signal, index))
            lines.append("")

    if grouped["travel_notice"]:
        lines.append("Travel health notice findings:")
        for index, signal in enumerate(grouped["travel_notice"], start=1):
            lines.extend(format_signal_summary(signal, index))
            lines.append("")

    if grouped["other"]:
        lines.append("Other health-related findings:")
        for index, signal in enumerate(grouped["other"], start=1):
            lines.extend(format_signal_summary(signal, index))
            lines.append("")

    return lines


def should_show_reference_findings(
    destination_specific: List[Dict[str, Any]],
    weak_or_reference: List[Dict[str, Any]],
) -> bool:
    """
    Human-readable output should stay focused.

    If destination-specific findings exist, weak/global/reference findings are
    still preserved in the JSON contract, but hidden from the readable answer.
    This prevents irrelevant global notices, such as unrelated country alerts,
    from making the response look destination-specific.
    """
    if not weak_or_reference:
        return False

    if destination_specific:
        return False

    return True


def format_health_response_as_text(
    response: Dict[str, Any],
) -> str:
    location = response.get("location") or "the requested destination"
    signals = response.get("signals", [])
    warnings = response.get("warnings", [])
    errors = response.get("errors", [])

    lines: List[str] = []

    lines.append(f"Health risk summary for {location}")
    lines.append("")

    if errors:
        lines.append("I could not complete the health risk analysis because errors occurred:")
        for error in errors:
            lines.append(f"- {error}")
        return "\n".join(lines)

    lines.extend(build_plain_language_status(location, signals))
    lines.append("")

    if not signals:
        lines.append(
            "This does not prove the destination is risk-free. It only means "
            "the automated extraction did not identify clear signals from the "
            "configured sources."
        )
        return "\n".join(lines)

    topics = extract_detected_topics(signals)

    if topics:
        lines.append("Main detected health topics:")
        for topic in topics[:12]:
            lines.append(f"- {topic}")
        lines.append("")

    destination_specific = get_strong_destination_signals(signals)
    weak_or_reference = get_reference_or_weak_signals(signals)

    if destination_specific:
        lines.append("Destination-specific findings:")
        lines.append("")
        lines.extend(format_grouped_destination_findings(destination_specific))

    if should_show_reference_findings(destination_specific, weak_or_reference):
        lines.append("General/reference findings:")
        lines.append(
            "These findings come from trusted health sources, but they do not "
            "appear to explicitly mention the requested destination in the "
            "extracted text."
        )
        lines.append("")

        for index, signal in enumerate(weak_or_reference, start=1):
            lines.extend(format_signal_summary(signal, index))
            lines.append("")

    lines.append(
        "Important: this is automated travel-risk intelligence, not medical advice."
    )
    lines.append(
        "A downstream risk scoring or verification step should use the evidence, "
        "source references, confidence and destination relevance fields before "
        "making a final decision."
    )

    source_lines = format_source_list(response)

    if source_lines:
        lines.append("")
        lines.append("Trusted sources checked:")
        for source in source_lines:
            lines.append(f"- {source}")

    if warnings:
        lines.append("")
        lines.append("Warnings:")
        for warning in warnings:
            lines.append(f"- {warning}")

    return "\n".join(lines)