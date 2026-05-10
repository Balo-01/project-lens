from __future__ import annotations

from typing import Any, Dict, List

from .ai_fallback import (
    build_ai_fallback_signals,
    summarize_fallback_signals,
)
from .deterministic_extraction import (
    extract_health_signals,
    summarize_extraction_results,
)
from .output_contract import (
    build_error_response,
    build_health_risk_response,
)
from .page_fetcher import (
    fetch_pages_with_summary,
    filter_failed_fetches,
    filter_successful_fetches,
)
from .provider import (
    add_country_specific_sources,
    get_health_sources,
    normalize_location_name,
    summarize_sources,
)
from .schemas import (
    HealthRiskAgentRequest,
    request_to_state,
)


def validate_request(
    request: Dict[str, Any],
) -> HealthRiskAgentRequest:
    return HealthRiskAgentRequest(**request)


def collect_sources(
    state: Dict[str, Any],
    validated_request: HealthRiskAgentRequest,
) -> Dict[str, Any]:
    selected_sources = get_health_sources(
        trusted_sources=state.get("trustedSources"),
        include_reference_sources=validated_request.includeReferenceSources,
        include_paid_sources=validated_request.includePaidSources,
    )

    selected_sources = add_country_specific_sources(
        sources=selected_sources,
        location=state.get("arrivalLocation", ""),
    )

    state["sourcesUsed"] = selected_sources
    state["sourceSummary"] = summarize_sources(selected_sources)

    return state


def fetch_source_pages(
    state: Dict[str, Any],
) -> Dict[str, Any]:
    fetch_result = fetch_pages_with_summary(
        state.get("sourcesUsed", []),
    )

    state["fetchedSources"] = fetch_result.get("pages", [])
    state["fetchSummary"] = fetch_result.get("summary", {})

    return state


def collect_fetch_errors(
    state: Dict[str, Any],
) -> Dict[str, Any]:
    errors: List[str] = state.get("errors", [])
    warnings: List[str] = state.get("warnings", [])

    failed_fetches = filter_failed_fetches(
        state.get("fetchedSources", []),
    )

    for failure in failed_fetches:
        source = failure.get("source", {})
        source_name = source.get("name", "Unknown source")

        warning_message = (
            f"Failed to fetch content from '{source_name}': "
            f"{failure.get('error')}"
        )

        warnings.append(warning_message)

    state["errors"] = errors
    state["warnings"] = warnings

    return state


def run_deterministic_extraction(
    state: Dict[str, Any],
) -> Dict[str, Any]:
    successful_pages = filter_successful_fetches(
        state.get("fetchedSources", []),
    )

    extracted_signals = extract_health_signals(
        fetched_pages=successful_pages,
        arrival_location=state.get("arrivalLocation", ""),
        country_code=state.get("countryCode"),
    )

    state["extractedSignals"] = extracted_signals
    state["extractionSummary"] = summarize_extraction_results(
        extracted_signals,
    )

    return state


def apply_fallback_if_needed(
    state: Dict[str, Any],
) -> Dict[str, Any]:
    extracted_signals = state.get("extractedSignals", [])

    fallback_signals = build_ai_fallback_signals(
        arrival_location=state.get("arrivalLocation", ""),
        sources=state.get("sourcesUsed", []),
        existing_signals=extracted_signals,
    )

    state["normalizedSignals"] = fallback_signals
    state["fallbackSummary"] = summarize_fallback_signals(
        fallback_signals,
    )

    return state


def finalize_state(
    state: Dict[str, Any],
) -> Dict[str, Any]:
    normalized_signals = state.get("normalizedSignals", [])

    state["missingData"] = len(normalized_signals) == 0

    return state


def build_pipeline_response(
    state: Dict[str, Any],
) -> Dict[str, Any]:
    return build_health_risk_response(
        policy_request_id=state.get("policyRequestId"),
        location=state.get("arrivalLocation", ""),
        country_code=state.get("countryCode"),
        signals=state.get("normalizedSignals", []),
        sources_used=state.get("sourcesUsed", []),
        source_summary={
            **state.get("sourceSummary", {}),
            "fetchSummary": state.get("fetchSummary", {}),
            "extractionSummary": state.get("extractionSummary", {}),
            "fallbackSummary": state.get("fallbackSummary", {}),
        },
        errors=state.get("errors", []),
        warnings=state.get("warnings", []),
    )


def run_health_risk_pipeline(
    request: Dict[str, Any],
) -> Dict[str, Any]:
    try:
        validated_request = validate_request(request)

        state = request_to_state(validated_request).model_dump()

        normalized_location = normalize_location_name(
            state.get("arrivalLocation", ""),
        )

        state["arrivalLocation"] = normalized_location

        state = collect_sources(
            state=state,
            validated_request=validated_request,
        )

        state = fetch_source_pages(state)

        state = collect_fetch_errors(state)

        state = run_deterministic_extraction(state)

        state = apply_fallback_if_needed(state)

        state = finalize_state(state)

        return build_pipeline_response(state)

    except Exception as exc:
        arrival_location = (
            request.get("arrivalLocation", {}) or {}
        ).get("value", "")

        return build_error_response(
            error_message=f"{type(exc).__name__}: {str(exc)}",
            policy_request_id=request.get("policyRequestId"),
            location=normalize_location_name(arrival_location),
            country_code=(
                request.get("arrivalLocation", {}) or {}
            ).get("countryCode"),
        )