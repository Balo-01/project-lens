from __future__ import annotations

from typing import Any, Dict, List

from .schemas import (
    HealthRiskAgentResponse,
    HealthRiskSignal,
)


def safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def normalize_evidence(evidence: Any) -> List[Dict[str, Any]]:
    if not evidence:
        return []

    if isinstance(evidence, dict):
        return [evidence]

    if isinstance(evidence, list):
        return [
            item
            for item in evidence
            if isinstance(item, dict)
        ]

    return []


def normalize_string_list(value: Any) -> List[str]:
    if not value:
        return []

    if isinstance(value, list):
        return [
            str(item).strip()
            for item in value
            if str(item).strip()
        ]

    if isinstance(value, str):
        return [value.strip()] if value.strip() else []

    return []


def normalize_signal(signal: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "title": str(signal.get("title", "")).strip(),
        "description": str(signal.get("description", "")).strip(),
        "category": signal.get("category") or "unknown",
        "severity": signal.get("severity") or "unknown",
        "location": signal.get("location") or "",
        "sourceName": signal.get("sourceName") or "",
        "sourceUrl": signal.get("sourceUrl") or "",
        "evidence": normalize_evidence(signal.get("evidence")),
        "confidence": safe_int(signal.get("confidence"), 0),

        "diseases": normalize_string_list(signal.get("diseases")),
        "matchedKeywords": normalize_string_list(signal.get("matchedKeywords")),
        "locationRelevance": safe_int(signal.get("locationRelevance"), 0),
        "detectedAt": signal.get("detectedAt"),
        "sourceRole": signal.get("sourceRole") or "unknown",

        "fallback": bool(signal.get("fallback", False)),
        "countrySpecific": bool(signal.get("countrySpecific", False)),
        "cdcDestinationParser": bool(signal.get("cdcDestinationParser", False)),
    }


def normalize_signals(signals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized: List[Dict[str, Any]] = []

    for signal in signals:
        if not isinstance(signal, dict):
            continue

        try:
            normalized.append(normalize_signal(signal))
        except Exception:
            continue

    return normalized


def sort_signals(signals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    severity_rank = {
        "critical": 0,
        "high": 1,
        "medium": 2,
        "low": 3,
        "unknown": 4,
    }

    return sorted(
        signals,
        key=lambda signal: (
            severity_rank.get(signal.get("severity"), 99),
            -safe_int(signal.get("locationRelevance"), 0),
            -safe_int(signal.get("confidence"), 0),
            signal.get("title", ""),
        ),
    )


def build_response_metadata(
    signals: List[Dict[str, Any]],
    errors: List[str],
    warnings: List[str],
) -> Dict[str, Any]:
    severity_breakdown: Dict[str, int] = {}
    category_breakdown: Dict[str, int] = {}
    source_breakdown: Dict[str, int] = {}

    destination_specific = 0
    weak_or_reference = 0
    fallback_count = 0
    country_specific_count = 0
    cdc_destination_parser_count = 0

    all_diseases = set()
    all_keywords = set()

    for signal in signals:
        severity = signal.get("severity", "unknown")
        category = signal.get("category", "unknown")
        source_name = signal.get("sourceName", "unknown source")

        severity_breakdown[severity] = severity_breakdown.get(severity, 0) + 1
        category_breakdown[category] = category_breakdown.get(category, 0) + 1
        source_breakdown[source_name] = source_breakdown.get(source_name, 0) + 1

        if safe_int(signal.get("locationRelevance"), 0) > 0:
            destination_specific += 1
        else:
            weak_or_reference += 1

        if signal.get("fallback"):
            fallback_count += 1

        if signal.get("countrySpecific"):
            country_specific_count += 1

        if signal.get("cdcDestinationParser"):
            cdc_destination_parser_count += 1

        for disease in normalize_string_list(signal.get("diseases")):
            all_diseases.add(disease)

        for keyword in normalize_string_list(signal.get("matchedKeywords")):
            all_keywords.add(keyword)

    return {
        "totalSignals": len(signals),
        "destinationSpecificSignals": destination_specific,
        "weakOrReferenceSignals": weak_or_reference,
        "fallbackSignals": fallback_count,
        "countrySpecificSignals": country_specific_count,
        "cdcDestinationParserSignals": cdc_destination_parser_count,
        "severityBreakdown": severity_breakdown,
        "categoryBreakdown": category_breakdown,
        "sourceBreakdown": source_breakdown,
        "detectedDiseases": sorted(all_diseases),
        "matchedKeywords": sorted(all_keywords),
        "errorCount": len(errors),
        "warningCount": len(warnings),
    }


def remove_empty_values_from_signal(signal: Dict[str, Any]) -> Dict[str, Any]:
    required_fields = {
        "title",
        "description",
        "category",
        "severity",
        "location",
        "sourceName",
        "sourceUrl",
        "evidence",
        "confidence",
    }

    cleaned_signal: Dict[str, Any] = {}

    for key, value in signal.items():
        if key in required_fields:
            cleaned_signal[key] = value
            continue

        if value is None:
            continue

        if value == []:
            continue

        if value == "":
            continue

        cleaned_signal[key] = value

    return cleaned_signal


def build_health_risk_response(
    *,
    policy_request_id: str | None,
    location: str,
    country_code: str | None,
    signals: List[Dict[str, Any]],
    sources_used: List[Dict[str, Any]],
    source_summary: Dict[str, Any],
    errors: List[str],
    warnings: List[str],
) -> Dict[str, Any]:
    normalized_signals = normalize_signals(signals)
    sorted_signals = sort_signals(normalized_signals)

    metadata = build_response_metadata(
        signals=sorted_signals,
        errors=errors,
        warnings=warnings,
    )

    cleaned_signals = [
        remove_empty_values_from_signal(signal)
        for signal in sorted_signals
    ]

    validated_signals = [
        HealthRiskSignal(**signal)
        for signal in cleaned_signals
    ]

    response = HealthRiskAgentResponse(
        policyRequestId=policy_request_id,
        location=location,
        countryCode=country_code,
        signals=validated_signals,
        sourcesUsed=sources_used,
        sourceSummary={
            **source_summary,
            "metadata": metadata,
        },
        missingData=len(validated_signals) == 0,
        errors=errors,
        warnings=warnings,
    )

    return response.model_dump()


def build_error_response(
    *,
    error_message: str | None = None,
    errors: List[str] | None = None,
    warnings: List[str] | None = None,
    policy_request_id: str | None = None,
    location: str = "",
    country_code: str | None = None,
) -> Dict[str, Any]:
    normalized_errors: List[str] = []

    if error_message:
        normalized_errors.append(error_message)

    if errors:
        normalized_errors.extend(
            str(error).strip()
            for error in errors
            if str(error).strip()
        )

    normalized_warnings = [
        str(warning).strip()
        for warning in (warnings or [])
        if str(warning).strip()
    ]

    response = HealthRiskAgentResponse(
        policyRequestId=policy_request_id,
        location=location,
        countryCode=country_code,
        signals=[],
        sourcesUsed=[],
        sourceSummary={
            "metadata": {
                "totalSignals": 0,
                "destinationSpecificSignals": 0,
                "weakOrReferenceSignals": 0,
                "fallbackSignals": 0,
                "countrySpecificSignals": 0,
                "cdcDestinationParserSignals": 0,
                "severityBreakdown": {},
                "categoryBreakdown": {},
                "sourceBreakdown": {},
                "detectedDiseases": [],
                "matchedKeywords": [],
                "errorCount": len(normalized_errors),
                "warningCount": len(normalized_warnings),
            }
        },
        missingData=True,
        errors=normalized_errors,
        warnings=normalized_warnings,
    )

    return response.model_dump()