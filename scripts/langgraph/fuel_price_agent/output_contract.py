from __future__ import annotations

from datetime import datetime, timezone

from .country_tools import is_resolvable_country_code
from .schemas import (
    ExtractionMethod,
    FuelPriceAgentOutput,
    FuelPriceAgentRequest,
    FuelPriceData,
    FuelPriceEvidence,
    NotFoundLocation,
    SourceReference,
)

# Build the final output contract from collected evidence.
def build_output_contract(
    *,
    request: FuelPriceAgentRequest,
    evidence_items: list[FuelPriceEvidence],
    source_references_by_role: dict[str, list[SourceReference]],
    webscraping_attempted_roles: set[str],
    openai_fallback_attempted_roles: set[str],
) -> FuelPriceAgentOutput:
    output_retrieved_at = datetime.now(timezone.utc)
    evidence_by_role = {item.locationRole: item for item in evidence_items}
    not_found_locations: list[NotFoundLocation] = []
    final_evidence_items: list[FuelPriceEvidence] = []

    for location_role, input_location in (
        ("departure", request.departureLocation),
        ("arrival", request.arrivalLocation),
    ):
        existing_evidence = evidence_by_role.get(location_role)
        if existing_evidence is not None:
            final_evidence_items.append(existing_evidence)
            continue

        # Keep both output views aligned when no reliable evidence was found.
        reason = build_not_found_reason(
            country_code=input_location.countryCode,
            openai_was_attempted=location_role in openai_fallback_attempted_roles,
        )
        not_found_location = NotFoundLocation(
            locationRole=location_role,
            inputLocation=input_location,
            reason=reason,
            retrievedAt=output_retrieved_at,
        )
        not_found_locations.append(not_found_location)
        final_evidence_items.append(
            build_not_found_evidence_item(
                request=request,
                location_role=location_role,
                reason=reason,
                source_references=source_references_by_role.get(location_role, []),
                extraction_method=build_location_extraction_method(
                    location_role=location_role,
                    webscraping_attempted_roles=webscraping_attempted_roles,
                    openai_fallback_attempted_roles=openai_fallback_attempted_roles,
                ),
                retrieved_at=output_retrieved_at,
            )
        )

    return FuelPriceAgentOutput(
        policyRequestId=request.policyRequestId,
        travelDates=request.travelDates,
        fuelPriceEvidence=final_evidence_items,
        notFoundLocations=not_found_locations,
    )


# Build one output item when no reliable data was found.
def build_not_found_evidence_item(
    *,
    request: FuelPriceAgentRequest,
    location_role: str,
    reason: str,
    source_references: list[SourceReference],
    extraction_method: ExtractionMethod,
    retrieved_at: datetime,
) -> FuelPriceEvidence:
    input_location = request.departureLocation if location_role == "departure" else request.arrivalLocation
    return FuelPriceEvidence(
        locationRole=location_role,
        inputLocation=input_location,
        fuelPriceData=FuelPriceData(
            value="data_not_found",
            currency=None,
            unit="unknown",
            rawText=reason,
        ),
        sourceReferences=source_references,
        status="data_not_found",
        extractionMethod=extraction_method,
        retrievedAt=retrieved_at,
        reason=reason,
    )


# Build the method shown on a data_not_found location item.
def build_location_extraction_method(
    *,
    location_role: str,
    webscraping_attempted_roles: set[str],
    openai_fallback_attempted_roles: set[str],
) -> ExtractionMethod:
    webscraping_was_attempted = location_role in webscraping_attempted_roles
    openai_was_attempted = location_role in openai_fallback_attempted_roles

    if webscraping_was_attempted and openai_was_attempted:
        return "webscraping & openai"
    if openai_was_attempted:
        return "openai"
    return "webscraping"


# Build a clear data_not_found reason for one location.
def build_not_found_reason(*, country_code: str, openai_was_attempted: bool) -> str:
    country_code_is_resolvable = is_resolvable_country_code(country_code)

    if country_code_is_resolvable and openai_was_attempted:
        return (
            "Trusted web scraping sources did not provide direct kerosene fuel price evidence, "
            "and the OpenAI fallback did not find reliable evidence either."
        )

    if country_code_is_resolvable:
        return (
            "Trusted web scraping sources did not provide direct kerosene fuel price evidence, "
            "and OpenAI fallback was not configured for this run."
        )

    if openai_was_attempted:
        return (
            "The provided countryCode could not be resolved to a recognized country. "
            "Trusted web scraping did not produce usable evidence, and the OpenAI fallback "
            "did not find reliable kerosene fuel price evidence either."
        )

    return (
        "The provided countryCode could not be resolved to a recognized country. "
        "Trusted web scraping did not produce usable evidence, and OpenAI fallback "
        "was not configured for this run."
    )
