from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

from .ai_fallback import extract_model_fuel_price_data
from .country_tools import is_resolvable_country_code
from .deterministic_extraction import extract_deterministic_fuel_price_data
from .output_contract import build_output_contract
from .page_fetcher import TrustedFuelPricePageFetcher
from .provider import TrustedFuelPriceSourceProvider
from .schemas import (
    FuelPriceAgentRequest,
    FuelPriceData,
    FuelPriceEvidence,
    SourceReference,
    TrustedFuelPricePage,
    TrustedFuelPriceSource,
)


# Small container for evidence extraction results.
class EvidenceExtractionResult:
    # Store the data collected while processing trusted sources.
    def __init__(self) -> None:
        self.evidence_items: list[FuelPriceEvidence] = []
        self.references_by_role: dict[str, dict[str, SourceReference]] = {
            "departure": {},
            "arrival": {},
        }
        self.fulfilled_location_roles: set[str] = set()
        self.webscraping_attempted_roles: set[str] = set()
        self.openai_fallback_attempted_roles: set[str] = set()


# Validate the request, run the full pipeline, and return a JSON-safe dict.
def run_agent(
    *,
    models: Mapping[str, Any],
    request: dict | FuelPriceAgentRequest,
    source_provider: TrustedFuelPriceSourceProvider,
    page_fetcher: TrustedFuelPricePageFetcher,
) -> dict[str, Any]:
    validated_request = FuelPriceAgentRequest.model_validate(request)
    selected_sources = sorted(
        source_provider.get_sources(validated_request),
        key=lambda source: float(source.confidenceScore),
        reverse=True,
    )
    extraction_result = extract_evidence_from_sources(
        models=models,
        request=validated_request,
        selected_sources=selected_sources,
        page_fetcher=page_fetcher,
    )
    output = build_output_contract(
        request=validated_request,
        evidence_items=extraction_result.evidence_items,
        source_references_by_role={
            location_role: list(references_by_id.values())
            for location_role, references_by_id in extraction_result.references_by_role.items()
        },
        webscraping_attempted_roles=extraction_result.webscraping_attempted_roles,
        openai_fallback_attempted_roles=extraction_result.openai_fallback_attempted_roles,
    )
    return output.model_dump(mode="json")


# Process sources in confidence order and collect fuel price evidence.
def extract_evidence_from_sources(
    *,
    models: Mapping[str, Any],
    request: FuelPriceAgentRequest,
    selected_sources: list[TrustedFuelPriceSource],
    page_fetcher: TrustedFuelPricePageFetcher,
) -> EvidenceExtractionResult:
    if page_fetcher is None:
        raise RuntimeError("Fuel Price Agent requires a TrustedFuelPricePageFetcher instance.")

    extraction_model = select_extraction_model(models)
    result = EvidenceExtractionResult()
    sources_by_id = {source.sourceReferenceId: source for source in selected_sources}

    context = EvidenceContext(
        request=request,
        extraction_model=extraction_model,
        sources_by_id=sources_by_id,
        result=result,
    )

    for source in selected_sources:
        if result.fulfilled_location_roles == {"departure", "arrival"}:
            break

        source_pages = list(page_fetcher.fetch_pages(request, [source]))
        for location_role in ("departure", "arrival"):
            try_source_for_role(
                context=context,
                source=source,
                location_role=location_role,
                source_pages=source_pages,
            )

    if extraction_model is not None and not selected_sources:
        for location_role in ("departure", "arrival"):
            if location_role in result.fulfilled_location_roles:
                continue

            try_request_level_openai(
                context=context,
                source=None,
                location_role=location_role,
                reason="No trusted source was selected for this request.",
            )

    return result


# Select the configured model used for OpenAI fallback.
def select_extraction_model(models: Mapping[str, Any]) -> Any:
    return (
        models.get("extractor")
        or models.get("low_temp")
        or models.get("answer")
        or models.get("basic")
    )


# Small object that keeps shared evidence-building context.
class EvidenceContext:
    # Store request, model, source metadata, and current result.
    def __init__(
        self,
        *,
        request: FuelPriceAgentRequest,
        extraction_model: Any,
        sources_by_id: dict[str, TrustedFuelPriceSource],
        result: EvidenceExtractionResult,
    ) -> None:
        self.request = request
        self.extraction_model = extraction_model
        self.sources_by_id = sources_by_id
        self.result = result

    # Return the input location for departure or arrival.
    def input_location_for_role(self, location_role: str):
        return self.request.departureLocation if location_role == "departure" else self.request.arrivalLocation

    # Resolve the source metadata that should appear in one output item.
    def source_metadata_for_page(self, page: TrustedFuelPricePage) -> tuple[str, str, str, float]:
        source = self.sources_by_id.get(page.sourceReferenceId)
        source_name = page.sourceName or (source.sourceName if source else "Unknown source")
        source_url = page.sourceUrl or (source.sourceUrl if source else "")
        credibility = source.credibility if source else "unknown"
        confidence_score = float(
            page.confidenceScore
            if page.confidenceScore is not None
            else (source.confidenceScore if source else 0.0)
        )
        return source_name, source_url, credibility, confidence_score


# Remember one trusted source under the location role where it was tried.
def record_role_source_reference(
    result: EvidenceExtractionResult,
    *,
    location_role: str,
    source_reference_id: str,
    source_name: str,
    source_url: str,
    credibility: str,
    confidence_score: float,
) -> None:
    result.references_by_role[location_role][source_reference_id] = SourceReference(
        sourceReferenceId=source_reference_id,
        sourceName=source_name,
        sourceUrl=source_url,
        credibility=credibility,
        confidenceScore=confidence_score,
    )


# Return trusted sources in the same order they were tried for one role.
def source_references_for_role(
    result: EvidenceExtractionResult,
    *,
    location_role: str,
) -> list[SourceReference]:
    return list(result.references_by_role.get(location_role, {}).values())


# Add one validated evidence item to the current result list.
def add_page_evidence(
    context: EvidenceContext,
    page: TrustedFuelPricePage,
    *,
    fuel_price_data: FuelPriceData,
    extraction_method: str,
) -> None:
    input_location = context.input_location_for_role(page.locationRole)
    source_name, source_url, credibility, confidence_score = context.source_metadata_for_page(page)

    record_role_source_reference(
        context.result,
        location_role=page.locationRole,
        source_reference_id=page.sourceReferenceId,
        source_name=source_name,
        source_url=source_url,
        credibility=credibility,
        confidence_score=confidence_score,
    )

    context.result.evidence_items.append(
        FuelPriceEvidence(
            locationRole=page.locationRole,
            inputLocation=input_location,
            fuelPriceData=fuel_price_data,
            sourceReferences=source_references_for_role(
                context.result,
                location_role=page.locationRole,
            ),
            status="data_found",
            extractionMethod=extraction_method,
            retrievedAt=(page.retrievedAt or datetime.now(timezone.utc).isoformat()),
        )
    )
    context.result.fulfilled_location_roles.add(page.locationRole)


# Add OpenAI fallback evidence when no trusted page was usable.
def add_openai_request_level_evidence(
    context: EvidenceContext,
    *,
    location_role: str,
    fuel_price_data: FuelPriceData,
) -> None:
    input_location = context.input_location_for_role(location_role)
    retrieved_at = datetime.now(timezone.utc).isoformat()

    context.result.evidence_items.append(
        FuelPriceEvidence(
            locationRole=location_role,
            inputLocation=input_location,
            fuelPriceData=fuel_price_data,
            sourceReferences=source_references_for_role(
                context.result,
                location_role=location_role,
            ),
            status="data_found",
            extractionMethod="openai",
            retrievedAt=retrieved_at,
        )
    )
    context.result.fulfilled_location_roles.add(location_role)


# Use OpenAI without page text when a source has no usable page.
def try_request_level_openai(
    *,
    context: EvidenceContext,
    source: TrustedFuelPriceSource | None,
    location_role: str,
    reason: str,
) -> bool:
    if context.extraction_model is None:
        return False

    input_location = context.input_location_for_role(location_role)
    source_name = source.sourceName if source else "OpenAI fallback after trusted web scraping"
    context.result.openai_fallback_attempted_roles.add(location_role)
    model_result = extract_model_fuel_price_data(
        context.extraction_model,
        page_text="",
        location_role=location_role,
        country_code=input_location.countryCode,
        source_name=source_name,
        input_location_value=input_location.value,
        input_location_type=input_location.type,
        fallback_reason=reason,
    )
    if model_result is None:
        return False

    fuel_price_data, _ = model_result
    add_openai_request_level_evidence(
        context,
        location_role=location_role,
        fuel_price_data=fuel_price_data,
    )
    return True


# Use OpenAI on one trusted page after deterministic parsing fails.
def try_page_openai(context: EvidenceContext, page: TrustedFuelPricePage) -> bool:
    if context.extraction_model is None:
        return False

    source_name, _, _, _ = context.source_metadata_for_page(page)
    input_location = context.input_location_for_role(page.locationRole)
    context.result.openai_fallback_attempted_roles.add(page.locationRole)
    model_result = extract_model_fuel_price_data(
        context.extraction_model,
        page_text=page.pageText,
        location_role=page.locationRole,
        country_code=page.lookupLocation.countryCode,
        source_name=source_name,
        input_location_value=input_location.value,
        input_location_type=input_location.type,
        fallback_reason="Deterministic web scraping failed for this trusted source page.",
    )
    if model_result is None:
        return False

    fuel_price_data, _ = model_result
    add_page_evidence(
        context,
        page,
        fuel_price_data=fuel_price_data,
        extraction_method="openai",
    )
    return True


# Follow one source in order: web scraping, then OpenAI fallback.
def try_source_for_role(
    *,
    context: EvidenceContext,
    source: TrustedFuelPriceSource,
    location_role: str,
    source_pages: list[TrustedFuelPricePage],
) -> None:
    if location_role in context.result.fulfilled_location_roles:
        return

    # Record the source as attempted before extraction starts for this role.
    context.result.webscraping_attempted_roles.add(location_role)
    record_role_source_reference(
        context.result,
        location_role=location_role,
        source_reference_id=source.sourceReferenceId,
        source_name=source.sourceName,
        source_url=source.sourceUrl,
        credibility=source.credibility,
        confidence_score=float(source.confidenceScore),
    )
    role_pages = [page for page in source_pages if page.locationRole == location_role]

    # First try deterministic parsing on every usable page for this role.
    for page in role_pages:
        if not is_resolvable_country_code(page.lookupLocation.countryCode):
            continue

        input_location = context.input_location_for_role(page.locationRole)
        fuel_price_data = extract_deterministic_fuel_price_data(page, input_location)
        if fuel_price_data is None:
            continue

        add_page_evidence(context, page, fuel_price_data=fuel_price_data, extraction_method="webscraping")
        return

    # Then try the fallback model on the same trusted page text.
    for page in role_pages:
        if try_page_openai(context, page):
            return

    if role_pages:
        return

    # If the source returned no usable page, fall back to request-level OpenAI.
    input_location = context.input_location_for_role(location_role)
    if not is_resolvable_country_code(input_location.countryCode):
        reason = (
            "The input country code could not be resolved. "
            f"Source {source.sourceReferenceId} did not return usable page text "
            "after runtime web scraping."
        )
    else:
        reason = f"Source {source.sourceReferenceId} did not return usable page text after runtime web scraping."

    try_request_level_openai(
        context=context,
        source=source,
        location_role=location_role,
        reason=reason,
    )
