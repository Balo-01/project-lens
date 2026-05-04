from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

# Keep imports valid from the real project and from the delivered zip.
PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    from scripts.langgraph.fuel_price_agent import page_fetcher as page_fetcher_module
    from scripts.langgraph.fuel_price_agent import pipeline as pipeline_module
    from scripts.langgraph.fuel_price_agent.ai_fallback import (
        build_extraction_prompt,
        extract_model_fuel_price_data,
        model_price_value_is_positive,
        model_raw_text_has_positive_numeric,
        safe_json,
    )
    from scripts.langgraph.fuel_price_agent.country_tools import (
        country_slug_candidates,
        country_name_candidates,
        is_resolvable_country_code,
        primary_zone_for_country_code,
        zone_from_region_value,
        zone_candidates_for_location,
    )
    from scripts.langgraph.fuel_price_agent.deterministic_extraction import (
        extract_country_chart_fuel_price_data,
        extract_country_table_fuel_price_data,
        extract_deterministic_fuel_price_data,
        extract_global_reference_price_fuel_data,
        extract_reference_price_fuel_data_in_source_order,
        extract_zone_reference_price_fuel_data,
        parse_numeric_value,
    )
    from scripts.langgraph.fuel_price_agent.fuel_agent_runner import call_fuel_agent_with_request
    from scripts.langgraph.fuel_price_agent.output_contract import (
        build_not_found_reason,
        build_output_contract,
    )
    from scripts.langgraph.fuel_price_agent.page_fetcher import (
        RuntimeTrustedFuelPricePageFetcher,
        build_fetch_urls,
        fetch_source_pages,
        extract_chart_price_rows_from_html,
        extract_structured_price_table_image_urls,
        html_to_text,
        is_safe_http_url,
        normalize_structured_zone_label,
        ocr_structured_price_table_text,
        read_limited_response,
        source_page_text_has_country_price_signal,
    )
    from scripts.langgraph.fuel_price_agent.page_text import (
        extract_keyword_windows,
        extract_pattern_based_relevant_text,
        prepare_page_text_for_source,
    )
    from scripts.langgraph.fuel_price_agent.pipeline import run_agent, select_extraction_model
    from scripts.langgraph.fuel_price_agent.provider import (
        JsonTrustedFuelPriceSourceProvider,
        normalize_capability_set,
        normalize_coverage_set,
        source_applies_to_country,
        source_covers_route,
    )
    from scripts.langgraph.fuel_price_agent.runtime import (
        build_models,
        build_page_fetcher,
        build_provider,
        build_runner_argument_parser,
        load_request_from_cli_args,
        normalize_request_payload,
    )
    from scripts.langgraph.fuel_price_agent.schemas import (
        FuelPriceAgentRequest,
        FuelPriceData,
        FuelPriceEvidence,
        SourceReference,
        TrustedFuelPricePage,
        TrustedFuelPriceSource,
        normalize_country_code,
    )
except ModuleNotFoundError:
    ZIP_ROOT = Path(__file__).resolve().parent
    if str(ZIP_ROOT) not in sys.path:
        sys.path.insert(0, str(ZIP_ROOT))

    from scripts.langgraph.fuel_price_agent import page_fetcher as page_fetcher_module
    from scripts.langgraph.fuel_price_agent import pipeline as pipeline_module
    from scripts.langgraph.fuel_price_agent.ai_fallback import (
        build_extraction_prompt,
        extract_model_fuel_price_data,
        model_price_value_is_positive,
        model_raw_text_has_positive_numeric,
        safe_json,
    )
    from scripts.langgraph.fuel_price_agent.country_tools import (
        country_slug_candidates,
        country_name_candidates,
        is_resolvable_country_code,
        primary_zone_for_country_code,
        zone_from_region_value,
        zone_candidates_for_location,
    )
    from scripts.langgraph.fuel_price_agent.deterministic_extraction import (
        extract_country_chart_fuel_price_data,
        extract_country_table_fuel_price_data,
        extract_deterministic_fuel_price_data,
        extract_global_reference_price_fuel_data,
        extract_reference_price_fuel_data_in_source_order,
        extract_zone_reference_price_fuel_data,
        parse_numeric_value,
    )
    from scripts.langgraph.fuel_price_agent.fuel_agent_runner import call_fuel_agent_with_request
    from scripts.langgraph.fuel_price_agent.output_contract import (
        build_not_found_reason,
        build_output_contract,
    )
    from scripts.langgraph.fuel_price_agent.page_fetcher import (
        RuntimeTrustedFuelPricePageFetcher,
        build_fetch_urls,
        fetch_source_pages,
        extract_chart_price_rows_from_html,
        extract_structured_price_table_image_urls,
        html_to_text,
        is_safe_http_url,
        normalize_structured_zone_label,
        ocr_structured_price_table_text,
        read_limited_response,
        source_page_text_has_country_price_signal,
    )
    from scripts.langgraph.fuel_price_agent.page_text import (
        extract_keyword_windows,
        extract_pattern_based_relevant_text,
        prepare_page_text_for_source,
    )
    from scripts.langgraph.fuel_price_agent.pipeline import run_agent, select_extraction_model
    from scripts.langgraph.fuel_price_agent.provider import (
        JsonTrustedFuelPriceSourceProvider,
        normalize_capability_set,
        normalize_coverage_set,
        source_applies_to_country,
        source_covers_route,
    )
    from scripts.langgraph.fuel_price_agent.runtime import (
        build_models,
        build_page_fetcher,
        build_provider,
        build_runner_argument_parser,
        load_request_from_cli_args,
        normalize_request_payload,
    )
    from scripts.langgraph.fuel_price_agent.schemas import (
        FuelPriceAgentRequest,
        FuelPriceData,
        FuelPriceEvidence,
        SourceReference,
        TrustedFuelPricePage,
        TrustedFuelPriceSource,
        normalize_country_code,
    )


# This fixture makes pricing-zone tests stable when pycountry_convert is missing.
@pytest.fixture(autouse=True)
def stable_continent_mapping(monkeypatch):
    continent_by_country_code = {
        "AR": "SA",
        "AU": "OC",
        "BR": "SA",
        "CA": "NA",
        "CN": "AS",
        "EG": "AF",
        "FR": "EU",
        "GB": "EU",
        "JO": "AS",
        "JP": "AS",
        "KE": "AF",
        "MX": "NA",
        "NG": "AF",
        "RO": "EU",
        "RS": "EU",
        "TR": "AS",
        "US": "NA",
        "ZA": "AF",
    }

    # Return a stable continent code for known test countries.
    def country_alpha2_to_continent_code(country_code: str) -> str:
        normalized_country_code = str(country_code).strip().upper()
        if normalized_country_code not in continent_by_country_code:
            raise KeyError(normalized_country_code)
        return continent_by_country_code[normalized_country_code]

    monkeypatch.setitem(
        sys.modules,
        "pycountry_convert",
        SimpleNamespace(country_alpha2_to_continent_code=country_alpha2_to_continent_code),
    )


# Stable country prices used by offline web pages.
COUNTRY_PRICE_BY_CODE: dict[str, float] = {
    "AR": 1.042,
    "AU": 1.188,
    "BR": 1.031,
    "CA": 1.149,
    "CN": 0.991,
    "EG": 0.642,
    "FR": 1.104,
    "GB": 1.137,
    "JO": 0.776,
    "JP": 1.021,
    "KE": 1.066,
    "MX": 0.958,
    "NG": 0.834,
    "RO": 0.972,
    "RS": 1.011,
    "TR": 1.017,
    "US": 1.083,
    "ZA": 0.952,
}

# Stable reference-price rows used by offline price pages.
ZONE_ROW_BY_LABEL: dict[str, str] = {
    "Africa": "Africa | 2% | 449.36 cts/gal | 188.73 $/bbl | 1,489.77 $/t | 186.8 index value",
    "Asia & Oceania": "Asia & Oceania | 22% | 433.29 cts/gal | 181.98 $/bbl | 1,437.64 $/t | 520.0 index value",
    "Europe & CIS": "Europe & CIS | 28% | 446.07 cts/gal | 187.35 $/bbl | 1,478.20 $/t | 504.8 index value",
    "Latin America & Caribbean": "Latin America & Caribbean | 4% | 433.84 cts/gal | 182.21 $/bbl | 1,439.50 $/t | 504.8 index value",
    "Middle East": "Middle East | 5% | 415.27 cts/gal | 174.41 $/bbl | 1,377.84 $/t | 520.8 index value",
    "North America": "North America | 39% | 410.04 cts/gal | 172.21 $/bbl | 1,360.49 $/t | 457.8 index value",
}

# Stable reference prices used by offline price assertions.
ZONE_REFERENCE_PRICE_BY_LABEL: dict[str, float] = {
    "Africa": 1489.77,
    "Asia & Oceania": 1437.64,
    "Europe & CIS": 1478.20,
    "Latin America & Caribbean": 1439.50,
    "Middle East": 1377.84,
    "North America": 1360.49,
}

# Stable gallon prices used when the parser reads row values left to right.
ZONE_GALLON_PRICE_BY_LABEL: dict[str, float] = {
    "Africa": 449.36,
    "Asia & Oceania": 433.29,
    "Europe & CIS": 446.07,
    "Latin America & Caribbean": 433.84,
    "Middle East": 415.27,
    "North America": 410.04,
}


# Format prices in a stable way for test text.
def format_price(value: float) -> str:
    return f"{value:.3f}".rstrip("0").rstrip(".")


# Return a small valid request used by unit tests.
def valid_request() -> dict:
    return {
        "policyRequestId": "PR-UNIT-001",
        "departureLocation": {"value": "Bucharest", "type": "city", "countryCode": "RO"},
        "arrivalLocation": {"value": "Paris", "type": "city", "countryCode": "FR"},
        "travelDates": {"startDate": "2026-06-10", "endDate": "2026-06-17"},
    }


# Build a trusted source payload for offline tests.
def source_payload(source_reference_id: str, **overrides) -> dict:
    payload = {
        "sourceReferenceId": source_reference_id,
        "sourceName": source_reference_id,
        "sourceUrl": f"https://example.com/{source_reference_id}",
        "allowedFor": ["Fuel Price Agent"],
        "supportedLocationLevel": "country",
        "supportedFuelType": "kerosene",
        "sourceType": "test",
        "primaryRiskArea": "fuel",
        "credibility": "test",
        "priority": 1,
        "dataFormat": "html",
        "confidenceScore": 50,
        "access": "test",
        "coverage": "global",
        "dataProvided": ["kerosene prices"],
        "scrapingMethod": "test",
        "scrapingDifficulty": "low",
        "updateFrequency": "test",
        "useCase": ["unit tests"],
        "notes": "test source",
        "scrapingSuitability": "test",
        "legalTosRisk": "low",
    }
    payload.update(overrides)
    return payload


# Build a trusted source model for offline tests.
def build_source(source_reference_id: str, **overrides) -> TrustedFuelPriceSource:
    return TrustedFuelPriceSource.model_validate(source_payload(source_reference_id, **overrides))


# Build offline country text that looks like a source page.
def build_country_page_text(country_code: str) -> str:
    country_name = country_name_candidates(country_code)[0]
    price = COUNTRY_PRICE_BY_CODE[country_code]
    return (
        f"{country_name} Kerosene prices, 27-Apr-2026. "
        f"The current price of kerosene in {country_name} is USD {format_price(price)} per liter. "
        f"{country_name} Kerosene prices Current price {format_price(price)} "
        "Measure USD/Liter Last update 2026-04-27 Data frequency Weekly"
    )


# Build offline chart text that looks like reconstructed HTML rows.
def build_country_chart_text(country_code: str) -> str:
    country_name = country_name_candidates(country_code)[0]
    price = COUNTRY_PRICE_BY_CODE[country_code]
    return f"Structured price chart rows:\n{country_name}* | {format_price(price)} USD/Liter"


# Build offline reference-price text.
def build_zone_reference_text() -> str:
    return "\n".join([
        "Fuel Price Analysis",
        "The global average jet fuel price last week fell to $179.46/bbl.",
        *ZONE_ROW_BY_LABEL.values(),
    ])


# Build one offline fetched page for the pipeline.
def build_page(
    *,
    source: TrustedFuelPriceSource,
    country_code: str,
    location_role: str,
    page_text: str,
) -> TrustedFuelPricePage:
    return TrustedFuelPricePage(
        sourceReferenceId=source.sourceReferenceId,
        sourceName=source.sourceName,
        sourceUrl=source.sourceUrl,
        confidenceScore=source.confidenceScore,
        locationRole=location_role,
        lookupLocation={"type": "country", "countryCode": country_code},
        pageText=page_text,
        retrievedAt="2026-04-29T00:00:00+00:00",
    )


# Static provider used by offline pipeline tests.
class StaticProvider:
    # Store source objects in a fixed order.
    def __init__(self, sources: list[TrustedFuelPriceSource]):
        self.sources = sources

    # Return the configured source objects.
    def get_sources(self, request: FuelPriceAgentRequest) -> list[TrustedFuelPriceSource]:
        return self.sources


# Fetcher that returns deterministic country pages.
class CountryPageFetcher:
    # Store each source id requested by the pipeline.
    def __init__(self) -> None:
        self.fetch_order: list[str] = []

    # Return one page for departure and one for arrival.
    def fetch_pages(self, request: FuelPriceAgentRequest, sources) -> list[TrustedFuelPricePage]:
        source = sources[0]
        self.fetch_order.append(source.sourceReferenceId)
        return [
            build_page(
                source=source,
                country_code=request.departureLocation.countryCode,
                location_role="departure",
                page_text=build_country_page_text(request.departureLocation.countryCode),
            ),
            build_page(
                source=source,
                country_code=request.arrivalLocation.countryCode,
                location_role="arrival",
                page_text=build_country_page_text(request.arrivalLocation.countryCode),
            ),
        ]


# Fetcher that returns deterministic country chart pages.
class CountryChartFetcher:
    # Return one chart page for departure and one for arrival.
    def fetch_pages(self, request: FuelPriceAgentRequest, sources) -> list[TrustedFuelPricePage]:
        source = sources[0]
        return [
            build_page(
                source=source,
                country_code=request.departureLocation.countryCode,
                location_role="departure",
                page_text=build_country_chart_text(request.departureLocation.countryCode),
            ),
            build_page(
                source=source,
                country_code=request.arrivalLocation.countryCode,
                location_role="arrival",
                page_text=build_country_chart_text(request.arrivalLocation.countryCode),
            ),
        ]


# Fetcher that returns deterministic reference-price pages.
class ZoneReferenceFetcher:
    # Return one reference-price page for each route role.
    def fetch_pages(self, request: FuelPriceAgentRequest, sources) -> list[TrustedFuelPricePage]:
        source = sources[0]
        reference_text = build_zone_reference_text()
        return [
            build_page(
                source=source,
                country_code=request.departureLocation.countryCode,
                location_role="departure",
                page_text=reference_text,
            ),
            build_page(
                source=source,
                country_code=request.arrivalLocation.countryCode,
                location_role="arrival",
                page_text=reference_text,
            ),
        ]


# Fetcher that returns pages with no deterministic price.
class BlankPageFetcher:
    # Return blank pages for both roles.
    def fetch_pages(self, request: FuelPriceAgentRequest, sources) -> list[TrustedFuelPricePage]:
        source = sources[0]
        return [
            build_page(
                source=source,
                country_code=request.departureLocation.countryCode,
                location_role="departure",
                page_text="No usable kerosene price data on this page.",
            ),
            build_page(
                source=source,
                country_code=request.arrivalLocation.countryCode,
                location_role="arrival",
                page_text="No usable kerosene price data on this page.",
            ),
        ]


# Fetcher that returns deterministic-looking rows with zero values.
class ZeroValuePageFetcher:
    # Return zero-valued pages for both roles to force deterministic rejection.
    def fetch_pages(self, request: FuelPriceAgentRequest, sources) -> list[TrustedFuelPricePage]:
        source = sources[0]
        return [
            build_page(
                source=source,
                country_code=request.departureLocation.countryCode,
                location_role="departure",
                page_text=(
                    "Current price 0.0 Measure USD/Liter "
                    "Europe & CIS | 28% | 0.0 cts/gal | 0.0 $/bbl | 0.0 $/t"
                ),
            ),
            build_page(
                source=source,
                country_code=request.arrivalLocation.countryCode,
                location_role="arrival",
                page_text=(
                    "Current price 0 Measure USD/Liter "
                    "Europe & CIS | 28% | 0 cts/gal | 0 $/bbl | 0 $/t"
                ),
            ),
        ]


# Fetcher that returns no pages for request-level fallback tests.
class NoPageFetcher:
    # Return no pages for the requested source.
    def fetch_pages(self, request: FuelPriceAgentRequest, sources) -> list[TrustedFuelPricePage]:
        return []


# Fetcher that makes departure succeed by web and arrival use OpenAI.
class MixedWebAndBlankFetcher:
    # Return one country page and one blank page.
    def fetch_pages(self, request: FuelPriceAgentRequest, sources) -> list[TrustedFuelPricePage]:
        source = sources[0]
        return [
            build_page(
                source=source,
                country_code=request.departureLocation.countryCode,
                location_role="departure",
                page_text=build_country_page_text(request.departureLocation.countryCode),
            ),
            build_page(
                source=source,
                country_code=request.arrivalLocation.countryCode,
                location_role="arrival",
                page_text="No usable kerosene price data on this page.",
            ),
        ]


class BlankDepartureCountryArrivalFetcher:
    # Return a blank departure page and a country arrival page.
    def fetch_pages(self, request: FuelPriceAgentRequest, sources) -> list[TrustedFuelPricePage]:
        source = sources[0]
        return [
            build_page(
                source=source,
                country_code=request.departureLocation.countryCode,
                location_role="departure",
                page_text="No usable kerosene price data on this page.",
            ),
            build_page(
                source=source,
                country_code=request.arrivalLocation.countryCode,
                location_role="arrival",
                page_text=build_country_page_text(request.arrivalLocation.countryCode),
            ),
        ]


# Fetcher that fails high source and succeeds low source.
class HighFailsLowSucceedsFetcher:
    # Store the order of source ids used by the pipeline.
    def __init__(self, low_source_id: str) -> None:
        self.low_source_id = low_source_id
        self.fetch_order: list[str] = []

    # Return blank pages for high source and country pages for low source.
    def fetch_pages(self, request: FuelPriceAgentRequest, sources) -> list[TrustedFuelPricePage]:
        source = sources[0]
        self.fetch_order.append(source.sourceReferenceId)
        if source.sourceReferenceId != self.low_source_id:
            return BlankPageFetcher().fetch_pages(request, sources)
        return CountryPageFetcher().fetch_pages(request, sources)


# Fake model used to test OpenAI fallback without network calls.
class FakeModel:
    # Store JSON text responses in call order.
    def __init__(self, *responses: str) -> None:
        self.response_texts = list(responses)
        self.calls: list[str] = []

    # Return the next configured response.
    def invoke(self, prompt: str):
        self.calls.append(prompt)
        if self.response_texts:
            return SimpleNamespace(content=self.response_texts.pop(0))
        return SimpleNamespace(content=json.dumps({"found": False}))


# Fake OpenAI Responses API used by fallback unit tests.
class FakeResponsesAPI:
    # Store one output text and keep each request for later assertions.
    def __init__(self, output_text: str) -> None:
        self.output_text = output_text
        self.calls: list[dict] = []

    # Return an object with output_text like the real Responses API.
    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(output_text=self.output_text)


# Fake model that exposes the OpenAI Responses API shape.
class FakeResponsesModel:
    # Store stable model settings and the fake responses client.
    def __init__(self, output_text: str) -> None:
        self.model_name = "gpt-test"
        self.temperature = 0
        self.max_tokens = 300
        self.top_p = 1.0
        self.responses = FakeResponsesAPI(output_text)


# Small response object used by download-limit tests.
class FakeReadableResponse:
    # Store raw bytes returned by read().
    def __init__(self, payload: bytes) -> None:
        self.payload = payload

    # Return the payload like an HTTP response body.
    def read(self, size: int = -1) -> bytes:
        if size < 0:
            return self.payload
        return self.payload[:size]


# Build a valid OpenAI fallback JSON response.
def openai_found_response(country_code: str, value: float = 1.23) -> str:
    return json.dumps({
        "found": True,
        "locationVerified": True,
        "lookupCountryCode": country_code,
        "fuelPriceData": {
            "fuelType": "kerosene",
            "value": value,
            "currency": "USD",
            "unit": "per_liter",
            "rawText": "OpenAI verified this location and returned fuel price evidence.",
        },
    })


# Build a valid OpenAI no-data JSON response.
def openai_not_found_response() -> str:
    return json.dumps({"found": False, "locationVerified": False})


# Assert that one timestamp string can be parsed.
def assert_iso_timestamp(value: str) -> None:
    datetime.fromisoformat(str(value).replace("Z", "+00:00"))


# Assert the common output contract for every result.
def assert_common_output_structure(output: dict, *, policy_request_id: str) -> None:
    assert output["agent"] == "Fuel Price Agent"
    assert output["policyRequestId"] == policy_request_id
    assert output["travelDates"]["startDate"]
    assert output["travelDates"]["endDate"]
    assert "sourceReferences" not in output
    assert "status" not in output
    assert "extractionMethod" not in output
    assert "retrievedAt" not in output

    evidence_items = output["fuelPriceEvidence"]
    assert [item["locationRole"] for item in evidence_items] == ["departure", "arrival"]
    for item in evidence_items:
        assert item["status"] in {"data_found", "data_not_found"}
        assert item["extractionMethod"] in {"webscraping", "openai", "webscraping & openai"}
        assert_iso_timestamp(item["retrievedAt"])
        assert item["inputLocation"]["value"]
        assert "lookupLocation" not in item
        assert item["fuelPriceData"]["fuelType"] == "kerosene"
        assert item["fuelPriceData"]["unit"] in {"per_liter", "per_gallon", "per_tonne", "unknown"}
        assert isinstance(item["sourceReferences"], list)
        assert "value" in item["fuelPriceData"]
        if item["status"] == "data_found":
            assert item["fuelPriceData"]["value"] != "data_not_found"
        else:
            assert item["fuelPriceData"]["value"] == "data_not_found"
            assert item["reason"]

        for reference in item["sourceReferences"]:
            assert reference["sourceReferenceId"]
            assert reference["sourceReferenceId"] != "src-openai-fallback"
            assert reference["sourceName"]
            assert reference["sourceUrl"]
            assert reference["credibility"]
            assert isinstance(reference["confidenceScore"], (float, int))

    for item in output["notFoundLocations"]:
        assert item["status"] == "data_not_found"
        assert item["reason"]
        assert_iso_timestamp(item["retrievedAt"])


# Assert all location items have data_found status.
def assert_all_locations_found(output: dict) -> None:
    assert output["notFoundLocations"] == []
    assert all(item["status"] == "data_found" for item in output["fuelPriceEvidence"])


# Assert all location items have data_not_found status.
def assert_all_locations_not_found(output: dict) -> None:
    assert len(output["notFoundLocations"]) == 2
    assert all(item["status"] == "data_not_found" for item in output["fuelPriceEvidence"])


# This test rejects invalid dates and country code shapes.
def test_request_validation_rejects_invalid_payloads():
    invalid_date_order = valid_request()
    invalid_date_order["travelDates"] = {"startDate": "2026-06-17", "endDate": "2026-06-10"}

    invalid_country_code = valid_request()
    invalid_country_code["departureLocation"]["countryCode"] = "ROUU"

    invalid_runtime_source = valid_request()
    invalid_runtime_source["departureLocation"]["sourceUrl"] = "https://untrusted.example"

    for payload in [invalid_date_order, invalid_country_code, invalid_runtime_source]:
        with pytest.raises(ValidationError):
            FuelPriceAgentRequest.model_validate(payload)


# This test accepts ISO alpha-2, ISO alpha-3, and unknown alpha-3 codes.
def test_country_code_normalization_supports_iso2_iso3_and_unknown_iso3():
    assert normalize_country_code("RO") == "RO"
    assert normalize_country_code("ROU") == "RO"
    assert normalize_country_code("ZZZ") == "ZZZ"


# This test keeps trusted source filtering and confidence ordering stable.
def test_provider_filters_sources_and_sorts_by_confidence(tmp_path):
    catalog_path = tmp_path / "trusted_sources.json"
    catalog_path.write_text(json.dumps({
        "sources": [
            source_payload("wrong-agent", allowedFor=["Other Agent"], confidenceScore=99),
            source_payload("wrong-fuel", supportedFuelType="diesel", confidenceScore=98),
            source_payload("wrong-level", supportedLocationLevel="city", confidenceScore=97),
            source_payload("valid-low", confidenceScore=50),
            source_payload("valid-high", confidenceScore=80),
        ]
    }), encoding="utf-8")

    sources = JsonTrustedFuelPriceSourceProvider(catalog_path).get_sources(
        FuelPriceAgentRequest.model_validate(valid_request())
    )
    assert [source.sourceReferenceId for source in sources] == ["valid-high", "valid-low"]


# This test parses JSON safely from model text.
def test_safe_json_handles_valid_wrapped_and_invalid_json():
    assert safe_json('{"a": 1}') == {"a": 1}
    assert safe_json('prefix {"b": 2} suffix') == {"b": 2}
    assert safe_json("not json") == {}


# This test parses numeric values safely.
def test_parse_numeric_value_handles_valid_and_invalid_values():
    assert parse_numeric_value("1,478.20") == 1478.2
    assert parse_numeric_value(" 123.45 ") == 123.45
    assert parse_numeric_value("bad") is None
    assert parse_numeric_value("") is None


# This test reads supported reference-price measurements in the same order they appear in the row.
def test_extract_reference_price_fuel_data_in_source_order_prefers_left_to_right_values():
    fuel_price_data = extract_reference_price_fuel_data_in_source_order(
        ZONE_ROW_BY_LABEL["Europe & CIS"]
    )
    assert fuel_price_data.value == ZONE_GALLON_PRICE_BY_LABEL["Europe & CIS"]
    assert fuel_price_data.currency == "US cents"
    assert fuel_price_data.unit == "per_gallon"


# This test can still extract a barrel value when that is the first available unit.
def test_extract_reference_price_fuel_data_in_source_order_can_use_barrel_value():
    fuel_price_data = extract_reference_price_fuel_data_in_source_order(
        "Middle East | 5% | 174.41 $/bbl | reference price summary"
    )
    assert fuel_price_data.value == 174.41
    assert fuel_price_data.currency == "USD"
    assert fuel_price_data.unit == "unknown"


# This test can still extract a tonne value when it is the only supported unit present.
def test_extract_reference_price_fuel_data_in_source_order_can_use_tonne_value():
    fuel_price_data = extract_reference_price_fuel_data_in_source_order(
        "Asia & Oceania | 1,437.64 $/t | reference price summary"
    )
    assert fuel_price_data.value == 1437.64
    assert fuel_price_data.currency == "USD"
    assert fuel_price_data.unit == "per_tonne"


# This test checks chart HTML row reconstruction.
def test_chart_html_parser_reconstructs_country_rows():
    sample_html = """
    <div class="outsideTitle outsideTitleElement"><a href="/Iran/kerosene_prices/">Iran&nbsp;</a></div>
    <div class="outsideTitle outsideTitleElement"><a href="/Jordan/kerosene_prices/">Jordan*</a></div>
    <div style="position: absolute; top: 2px; left: 7px; height: 15px; color: #000000;">0.003</div>
    <div style="position: absolute; top: 2px; left: 7px; height: 15px; color: #000000;">0.776</div>
    """
    rows = extract_chart_price_rows_from_html(sample_html)
    assert rows.splitlines() == ["Iran | 0.003 USD/Liter", "Jordan* | 0.776 USD/Liter"]


# This test checks country table extraction.
def test_country_table_parser_extracts_per_liter_price():
    fuel_price_data = extract_country_table_fuel_price_data(build_country_page_text("JO"))
    assert fuel_price_data.value == COUNTRY_PRICE_BY_CODE["JO"]
    assert fuel_price_data.unit == "per_liter"


# This test checks country chart extraction.
def test_country_chart_parser_extracts_per_liter_price():
    fuel_price_data = extract_country_chart_fuel_price_data(build_country_chart_text("JO"), country_code="JO")
    assert fuel_price_data.value == COUNTRY_PRICE_BY_CODE["JO"]
    assert fuel_price_data.unit == "per_liter"


# This test checks regional reference-price extraction.
def test_zone_reference_price_parser_extracts_regional_price_for_country():
    fuel_price_data = extract_zone_reference_price_fuel_data(
        build_zone_reference_text(),
        country_code="FR",
        location_value="Paris",
        location_type="city",
    )
    assert fuel_price_data.value == ZONE_GALLON_PRICE_BY_LABEL["Europe & CIS"]
    assert fuel_price_data.unit == "per_gallon"


# This test checks global reference-price extraction.
def test_global_reference_price_parser_extracts_global_price():
    fuel_price_data = extract_global_reference_price_fuel_data(
        "Fuel Price Analysis The global average jet fuel price last week fell to $179.46/bbl."
    )
    assert fuel_price_data.value == 179.46
    assert fuel_price_data.unit == "unknown"


# This test accepts more generic global aviation wording.
def test_global_reference_price_parser_accepts_generic_world_aviation_wording():
    fuel_price_data = extract_global_reference_price_fuel_data(
        "Weekly summary: worldwide aviation fuel reference index moved to $181.98/bbl after market updates."
    )
    assert fuel_price_data.value == 181.98
    assert fuel_price_data.unit == "unknown"


# This test prefers structured chart rows in relevant text.
def test_relevant_text_prefers_structured_chart_rows():
    noisy_text = ("Glossary USD/Liter cts/gal $/bbl fuel monitor " * 20) + build_country_chart_text("JO")
    relevant_text = extract_pattern_based_relevant_text(
        raw_page_text=noisy_text,
        location_value="Amman",
        location_type="city",
        country_code="JO",
    )
    assert "Jordan" in relevant_text
    assert "USD/Liter" in relevant_text


# This test prefers regional reference-price table text when useful.
def test_relevant_text_prefers_regional_reference_price_table():
    noisy_text = ("Glossary USD/Liter cts/gal $/bbl fuel monitor " * 20) + build_zone_reference_text()
    relevant_text = extract_pattern_based_relevant_text(
        raw_page_text=noisy_text,
        location_value="Toronto",
        location_type="city",
        country_code="CA",
    )
    assert ZONE_ROW_BY_LABEL["North America"] in relevant_text


# This test rejects unsafe URLs used by runtime scraping.
def test_url_safety_rejects_local_and_private_addresses():
    assert is_safe_http_url("https://example.com/fuel") is True
    assert is_safe_http_url("http://127.0.0.1/private") is False
    assert is_safe_http_url("http://localhost/private") is False
    assert is_safe_http_url("file:///etc/passwd") is False


# This test builds expected source URLs for sources with country-specific pages.
def test_build_fetch_urls_adds_country_specific_source_urls():
    source = build_source("src-globalpetrolprices", sourceUrl="https://www.globalpetrolprices.com/")
    urls = build_fetch_urls(source=source, country_code="RO")
    assert any("kerosene_prices" in url for url in urls)


# This test checks country and zone helper behavior.
def test_country_and_zone_helpers_handle_known_and_unknown_codes():
    assert country_name_candidates("RO")
    assert is_resolvable_country_code("RO") is True
    assert is_resolvable_country_code("ZZZ") is False
    assert "Europe & CIS" in zone_candidates_for_location(
        country_code="FR",
        location_value="Paris",
        location_type="city",
    )


# This test expands deterministic text aliases for stable matching and slugs.
def test_country_name_candidates_expand_safe_text_variants():
    saint_lucia_aliases = country_name_candidates("LC")
    bosnia_aliases = country_name_candidates("BA")
    assert "St. Lucia" in saint_lucia_aliases
    assert "Bosnia & Herzegovina" in bosnia_aliases


# This test checks the common output contract for webscraping success.
def test_pipeline_uses_country_page_webscraping_without_openai():
    source = build_source("src-globalpetrolprices", confidenceScore=91)
    output = run_agent(
        models={},
        request=valid_request(),
        source_provider=StaticProvider([source]),
        page_fetcher=CountryPageFetcher(),
    )
    assert_common_output_structure(output, policy_request_id="PR-UNIT-001")
    assert_all_locations_found(output)
    assert {item["extractionMethod"] for item in output["fuelPriceEvidence"]} == {"webscraping"}


# This test checks the common output contract for chart webscraping success.
def test_pipeline_uses_country_chart_webscraping_without_openai():
    source = build_source("src-globalpetrolprices", confidenceScore=91)
    output = run_agent(
        models={},
        request=valid_request(),
        source_provider=StaticProvider([source]),
        page_fetcher=CountryChartFetcher(),
    )
    assert_common_output_structure(output, policy_request_id="PR-UNIT-001")
    assert_all_locations_found(output)
    assert output["fuelPriceEvidence"][0]["fuelPriceData"]["unit"] == "per_liter"


# This test checks the common output contract for reference-price webscraping success.
def test_pipeline_uses_zone_reference_price_webscraping_without_openai():
    source = build_source("src-iata-jet-fuel-monitor", confidenceScore=89)
    output = run_agent(
        models={},
        request=valid_request(),
        source_provider=StaticProvider([source]),
        page_fetcher=ZoneReferenceFetcher(),
    )
    assert_common_output_structure(output, policy_request_id="PR-UNIT-001")
    assert_all_locations_found(output)
    assert output["fuelPriceEvidence"][0]["fuelPriceData"]["unit"] == "per_gallon"


# This test checks source confidence order and fallback to the next source.
def test_pipeline_tries_high_confidence_source_before_low_confidence_source():
    high_source = build_source("high-source", confidenceScore=90)
    low_source = build_source("low-source", confidenceScore=50)
    model = FakeModel(openai_not_found_response(), openai_not_found_response())
    fetcher = HighFailsLowSucceedsFetcher(low_source_id="low-source")

    output = run_agent(
        models={"extractor": model},
        request=valid_request(),
        source_provider=StaticProvider([low_source, high_source]),
        page_fetcher=fetcher,
    )
    assert_common_output_structure(output, policy_request_id="PR-UNIT-001")
    assert_all_locations_found(output)
    assert fetcher.fetch_order == ["high-source", "low-source"]
    assert {item["extractionMethod"] for item in output["fuelPriceEvidence"]} == {"webscraping"}
    for item in output["fuelPriceEvidence"]:
        assert [reference["sourceReferenceId"] for reference in item["sourceReferences"]] == [
            "high-source",
            "low-source",
        ]


# This test checks OpenAI fallback after web pages fail.
def test_pipeline_uses_openai_after_webscraping_finds_no_data():
    source = build_source("src-iata-jet-fuel-monitor", confidenceScore=89)
    model = FakeModel(openai_found_response("RO", 1.11), openai_found_response("FR", 1.22))
    output = run_agent(
        models={"extractor": model},
        request=valid_request(),
        source_provider=StaticProvider([source]),
        page_fetcher=BlankPageFetcher(),
    )
    assert_common_output_structure(output, policy_request_id="PR-UNIT-001")
    assert_all_locations_found(output)
    assert {item["extractionMethod"] for item in output["fuelPriceEvidence"]} == {"openai"}


# This test rejects 0/0.0 deterministic values and uses OpenAI fallback instead.
def test_pipeline_rejects_zero_scraped_values_and_uses_openai_fallback():
    source = build_source("src-iata-jet-fuel-monitor", confidenceScore=89)
    model = FakeModel(openai_found_response("RO", 1.11), openai_found_response("FR", 1.22))
    output = run_agent(
        models={"extractor": model},
        request=valid_request(),
        source_provider=StaticProvider([source]),
        page_fetcher=ZeroValuePageFetcher(),
    )
    assert_common_output_structure(output, policy_request_id="PR-UNIT-001")
    assert_all_locations_found(output)
    assert {item["extractionMethod"] for item in output["fuelPriceEvidence"]} == {"openai"}
    assert all(float(item["fuelPriceData"]["value"]) > 0 for item in output["fuelPriceEvidence"])


# This test rejects generic OpenAI output for fake country codes.
def test_pipeline_rejects_generic_openai_result_for_unknown_country_code():
    source = build_source("src-iata-jet-fuel-monitor", confidenceScore=89)
    request = {
        "policyRequestId": "PR-OPENAI-NOMAP",
        "departureLocation": {"value": "Unmapped City", "type": "city", "countryCode": "ZZZ"},
        "arrivalLocation": {"value": "Unmapped Land", "type": "city", "countryCode": "YYY"},
        "travelDates": {"startDate": "2029-01-01", "endDate": "2029-01-10"},
    }
    generic_region_response = json.dumps({
        "found": True,
        "locationVerified": False,
        "lookupCountryCode": "ZZZ",
        "fuelPriceData": {"fuelType": "kerosene", "value": "433.29", "currency": "US cents", "unit": "per_gallon"},
    })
    output = run_agent(
        models={"extractor": FakeModel(generic_region_response, generic_region_response)},
        request=request,
        source_provider=StaticProvider([source]),
        page_fetcher=BlankPageFetcher(),
    )
    assert_common_output_structure(output, policy_request_id="PR-OPENAI-NOMAP")
    assert_all_locations_not_found(output)
    assert {item["extractionMethod"] for item in output["fuelPriceEvidence"]} == {"webscraping & openai"}


# This test accepts OpenAI only when it verifies a real country.
def test_pipeline_accepts_verified_openai_country_resolution():
    source = build_source("src-iata-jet-fuel-monitor", confidenceScore=89)
    request = {
        "policyRequestId": "PR-SOFIA-OPENAI",
        "departureLocation": {"value": "Sofia", "type": "city", "countryCode": "XX"},
        "arrivalLocation": {"value": "Belgrade", "type": "city", "countryCode": "RS"},
        "travelDates": {"startDate": "2027-04-01", "endDate": "2027-04-08"},
    }
    output = run_agent(
        models={"extractor": FakeModel(openai_found_response("BG", 1.02))},
        request=request,
        source_provider=StaticProvider([source]),
        page_fetcher=BlankDepartureCountryArrivalFetcher(),
    )
    assert_common_output_structure(output, policy_request_id="PR-SOFIA-OPENAI")
    assert output["fuelPriceEvidence"][0]["status"] == "data_found"
    assert output["fuelPriceEvidence"][0]["extractionMethod"] == "openai"
    assert output["fuelPriceEvidence"][1]["status"] == "data_found"
    assert output["fuelPriceEvidence"][1]["extractionMethod"] == "webscraping"


# This test returns mixed webscraping and OpenAI evidence.
def test_pipeline_can_return_mixed_webscraping_and_openai_evidence():
    source = build_source("src-globalpetrolprices", confidenceScore=91)
    model = FakeModel(openai_found_response("FR", 1.33))
    output = run_agent(
        models={"extractor": model},
        request=valid_request(),
        source_provider=StaticProvider([source]),
        page_fetcher=MixedWebAndBlankFetcher(),
    )
    assert_common_output_structure(output, policy_request_id="PR-UNIT-001")
    assert_all_locations_found(output)
    assert [item["extractionMethod"] for item in output["fuelPriceEvidence"]] == ["webscraping", "openai"]


# This test returns same evidence shape when no data exists.
def test_pipeline_returns_data_not_found_with_same_evidence_shape():
    source = build_source("src-iata-jet-fuel-monitor", confidenceScore=89)
    output = run_agent(
        models={},
        request=valid_request(),
        source_provider=StaticProvider([source]),
        page_fetcher=BlankPageFetcher(),
    )
    assert_common_output_structure(output, policy_request_id="PR-UNIT-001")
    assert_all_locations_not_found(output)
    assert {item["extractionMethod"] for item in output["fuelPriceEvidence"]} == {"webscraping"}
    for item in output["fuelPriceEvidence"]:
        assert [reference["sourceReferenceId"] for reference in item["sourceReferences"]] == [
            "src-iata-jet-fuel-monitor"
        ]


# This test uses request-level OpenAI when a source returns no pages.
def test_pipeline_uses_request_level_openai_when_source_returns_no_pages():
    source = build_source("src-iata-jet-fuel-monitor", confidenceScore=89)
    model = FakeModel(openai_found_response("RO", 1.44), openai_found_response("FR", 1.55))
    output = run_agent(
        models={"extractor": model},
        request=valid_request(),
        source_provider=StaticProvider([source]),
        page_fetcher=NoPageFetcher(),
    )
    assert_common_output_structure(output, policy_request_id="PR-UNIT-001")
    assert_all_locations_found(output)
    assert {item["extractionMethod"] for item in output["fuelPriceEvidence"]} == {"openai"}
    assert all(
        [reference["sourceReferenceId"] for reference in item["sourceReferences"]] == ["src-iata-jet-fuel-monitor"]
        for item in output["fuelPriceEvidence"]
    )


# This test can use OpenAI even when no trusted sources are selected.
def test_pipeline_uses_openai_when_no_sources_are_selected():
    model = FakeModel(openai_found_response("RO", 1.44), openai_found_response("FR", 1.55))
    output = run_agent(
        models={"extractor": model},
        request=valid_request(),
        source_provider=StaticProvider([]),
        page_fetcher=NoPageFetcher(),
    )
    assert_common_output_structure(output, policy_request_id="PR-UNIT-001")
    assert_all_locations_found(output)
    assert {item["extractionMethod"] for item in output["fuelPriceEvidence"]} == {"openai"}
    assert all(item["sourceReferences"] == [] for item in output["fuelPriceEvidence"])


# This test returns no data when no sources and no model exist.
def test_pipeline_returns_data_not_found_when_no_sources_and_no_model_exist():
    output = run_agent(
        models={},
        request=valid_request(),
        source_provider=StaticProvider([]),
        page_fetcher=NoPageFetcher(),
    )
    assert_common_output_structure(output, policy_request_id="PR-UNIT-001")
    assert_all_locations_not_found(output)
    assert all(item["sourceReferences"] == [] for item in output["fuelPriceEvidence"])


# This test keeps attempted source order inside each location evidence item.
def test_source_references_are_nested_per_location():
    high_source = build_source("high-source", confidenceScore=90)
    low_source = build_source("low-source", confidenceScore=50)
    model = FakeModel(openai_not_found_response(), openai_not_found_response())
    fetcher = HighFailsLowSucceedsFetcher(low_source_id="low-source")
    output = run_agent(
        models={"extractor": model},
        request=valid_request(),
        source_provider=StaticProvider([low_source, high_source]),
        page_fetcher=fetcher,
    )
    for item in output["fuelPriceEvidence"]:
        assert [reference["sourceReferenceId"] for reference in item["sourceReferences"]] == [
            "high-source",
            "low-source",
        ]


# This test validates OpenAI extraction guard at function level.
def test_extract_model_fuel_price_data_requires_location_verification():
    model = FakeModel(json.dumps({
        "found": True,
        "locationVerified": False,
        "lookupCountryCode": "RO",
        "fuelPriceData": {"fuelType": "kerosene", "value": 1.0, "currency": "USD", "unit": "per_liter"},
    }))
    result = extract_model_fuel_price_data(
        model,
        page_text="No price data.",
        location_role="departure",
        country_code="RO",
        source_name="test-source",
        input_location_value="Bucharest",
        input_location_type="city",
        fallback_reason="test",
    )
    assert result is None


# This test rejects OpenAI country mismatch for known input countries.
def test_extract_model_fuel_price_data_rejects_country_mismatch():
    model = FakeModel(openai_found_response("FR", 1.0))
    result = extract_model_fuel_price_data(
        model,
        page_text="No price data.",
        location_role="departure",
        country_code="RO",
        source_name="test-source",
        input_location_value="Bucharest",
        input_location_type="city",
        fallback_reason="test",
    )
    assert result is None


# This test validates fuel unit normalization.
def test_fuel_price_data_normalizes_common_units():
    gallon_data = FuelPriceData(value="10", unit="cts/gal")
    tonne_data = FuelPriceData(value="20", unit="$/mt")
    barrel_data = FuelPriceData(value="30", unit="$/bbl")
    assert gallon_data.unit == "per_gallon"
    assert tonne_data.unit == "per_tonne"
    assert barrel_data.unit == "unknown"


# This test runs several ISO3 requests through deterministic country pages.
@pytest.mark.parametrize("request_payload", [
    {
        "policyRequestId": "PR-ISO3-RO-FR",
        "departureLocation": {"value": "Bucharest", "type": "city", "countryCode": "ROU"},
        "arrivalLocation": {"value": "Paris", "type": "city", "countryCode": "FRA"},
        "travelDates": {"startDate": "2026-06-10", "endDate": "2026-06-17"},
    },
    {
        "policyRequestId": "PR-ISO3-US-CA",
        "departureLocation": {"value": "JFK", "type": "airport", "countryCode": "USA"},
        "arrivalLocation": {"value": "Toronto", "type": "city", "countryCode": "CAN"},
        "travelDates": {"startDate": "2027-02-12", "endDate": "2027-02-18"},
    },
    {
        "policyRequestId": "PR-ISO3-JP-JO",
        "departureLocation": {"value": "Tokyo", "type": "city", "countryCode": "JPN"},
        "arrivalLocation": {"value": "Amman", "type": "city", "countryCode": "JOR"},
        "travelDates": {"startDate": "2026-07-01", "endDate": "2026-07-08"},
    },
])
def test_pipeline_handles_diverse_iso3_requests_with_country_pages(request_payload):
    source = build_source("src-globalpetrolprices", confidenceScore=91)
    output = run_agent(
        models={},
        request=request_payload,
        source_provider=StaticProvider([source]),
        page_fetcher=CountryPageFetcher(),
    )
    assert_common_output_structure(output, policy_request_id=request_payload["policyRequestId"])
    assert_all_locations_found(output)


# This test keeps the sync entry point simple and patchable.
def test_call_fuel_agent_with_request_returns_output_from_sync_entrypoint(monkeypatch):
    expected_output = {"agent": "Fuel Price Agent", "policyRequestId": "PR-PATCHED"}

    # Replace runtime dependencies so the test does not call network or OpenAI.
    def fake_run_agent(**kwargs):
        return expected_output

    monkeypatch.setattr(pipeline_module, "run_agent", fake_run_agent)
    import scripts.langgraph.fuel_price_agent.runtime as runtime_module
    monkeypatch.setattr(runtime_module, "validate_runtime_lock", lambda: None)
    output = call_fuel_agent_with_request(request=valid_request())
    assert output == expected_output


# This test loads request JSON from CLI arguments.
def test_cli_loader_reads_default_json_payload():
    parser = build_runner_argument_parser("test")
    args = parser.parse_args(["--request-json", json.dumps(valid_request())])
    loaded_request = load_request_from_cli_args(args)
    assert loaded_request["policyRequestId"] == "PR-UNIT-001"


# This test rejects an empty stdin CLI payload.
def test_cli_loader_rejects_empty_payload(monkeypatch):
    parser = build_runner_argument_parser("test")
    args = parser.parse_args(["--request-stdin"])
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(read=lambda: ""))
    with pytest.raises(ValueError):
        load_request_from_cli_args(args)


# This test returns a safe copy of the trusted source catalog.
def test_provider_get_source_catalog_returns_copy(tmp_path):
    catalog_path = tmp_path / "trusted_sources.json"
    catalog_path.write_text(json.dumps({
        "sources": [source_payload("copy-source", confidenceScore=77)]
    }), encoding="utf-8")

    provider = JsonTrustedFuelPriceSourceProvider(catalog_path)
    first_list = provider.get_source_catalog()
    first_list.clear()
    second_list = provider.get_source_catalog()

    assert [source.sourceReferenceId for source in second_list] == ["copy-source"]


# This test normalizes capability and coverage tokens from mixed input shapes.
def test_provider_normalizes_capability_and_coverage_tokens():
    capability_tokens = normalize_capability_set("Fuel Price Agent / kerosene; country")
    coverage_tokens = normalize_coverage_set({"global": True, "usa": True, "fra": True})

    assert capability_tokens == {"FUEL_PRICE_AGENT", "KEROSENE", "COUNTRY"}
    assert coverage_tokens == {"GLOBAL", "US", "FR"}


# This test keeps source coverage checks consistent for global, specific, and empty coverage.
def test_source_coverage_helpers_handle_global_specific_and_empty_values():
    specific_source = build_source("specific-source", coverage=["RO", "FR"])
    global_source = build_source("global-source", coverage="global")
    empty_source = build_source("empty-source", coverage={})

    assert source_covers_route(specific_source, {"RO", "US"}) is True
    assert source_covers_route(specific_source, {"US", "CA"}) is False
    assert source_applies_to_country(specific_source, "RO") is True
    assert source_applies_to_country(specific_source, "US") is False
    assert source_applies_to_country(global_source, "US") is True
    assert source_applies_to_country(empty_source, "US") is True


# This test builds clear not-found reasons for both resolvable and unresolvable countries.
def test_build_not_found_reason_covers_resolvable_and_unresolvable_cases():
    resolvable_reason = build_not_found_reason(country_code="RO", openai_was_attempted=False)
    unresolvable_reason = build_not_found_reason(country_code="ZZZ", openai_was_attempted=True)

    assert "OpenAI fallback was not configured" in resolvable_reason
    assert "could not be resolved" in unresolvable_reason


# This test keeps output role order stable and marks the attempted extraction method.
def test_build_output_contract_keeps_role_order_and_attempt_metadata():
    request = FuelPriceAgentRequest.model_validate(valid_request())
    arrival_evidence = FuelPriceEvidence(
        locationRole="arrival",
        inputLocation=request.arrivalLocation,
        fuelPriceData=FuelPriceData(value=1.22, currency="USD", unit="per_liter", rawText="Paris | 1.22 USD/Liter"),
        sourceReferences=[
            SourceReference(
                sourceReferenceId="src-arrival",
                sourceName="Arrival source",
                sourceUrl="https://example.com/arrival",
                credibility="high",
                confidenceScore=88.0,
            )
        ],
        status="data_found",
        extractionMethod="webscraping",
        retrievedAt="2026-04-29T00:00:00+00:00",
    )

    output = build_output_contract(
        request=request,
        evidence_items=[arrival_evidence],
        source_references_by_role={
            "departure": [
                SourceReference(
                    sourceReferenceId="src-departure",
                    sourceName="Departure source",
                    sourceUrl="https://example.com/departure",
                    credibility="high",
                    confidenceScore=89.0,
                )
            ],
            "arrival": arrival_evidence.sourceReferences,
        },
        webscraping_attempted_roles={"departure"},
        openai_fallback_attempted_roles={"departure"},
    )

    assert [item.locationRole for item in output.fuelPriceEvidence] == ["departure", "arrival"]
    assert output.fuelPriceEvidence[0].status == "data_not_found"
    assert output.fuelPriceEvidence[0].extractionMethod == "webscraping & openai"
    assert output.notFoundLocations[0].locationRole == "departure"


# This test keeps the value validator strict for bool, empty, and non-finite values.
def test_fuel_price_data_value_validator_rejects_bool_empty_and_non_finite_values():
    with pytest.raises(ValueError):
        FuelPriceData.validate_value(True)

    with pytest.raises(ValidationError):
        FuelPriceData(value="")

    with pytest.raises(ValidationError):
        FuelPriceData(value=float("inf"))


# This test accepts a real OpenAI country resolution when the input code is unknown.
def test_extract_model_fuel_price_data_accepts_verified_real_country_for_unknown_input():
    model = FakeModel(openai_found_response("BG", 1.02))
    result = extract_model_fuel_price_data(
        model,
        page_text="No direct page price was found.",
        location_role="departure",
        country_code="XX",
        source_name="test-source",
        input_location_value="Sofia",
        input_location_type="city",
        fallback_reason="test",
    )

    assert result is not None
    fuel_price_data, lookup_country_code = result
    assert fuel_price_data.value == 1.02
    assert lookup_country_code == "BG"


# This test rejects OpenAI payloads that miss required fuel price fields.
def test_extract_model_fuel_price_data_rejects_invalid_fuel_price_payload():
    model = FakeModel(json.dumps({
        "found": True,
        "locationVerified": True,
        "lookupCountryCode": "RO",
        "fuelPriceData": {
            "fuelType": "kerosene",
            "currency": "USD",
            "unit": "per_liter",
        },
    }))
    result = extract_model_fuel_price_data(
        model,
        page_text="No direct page price was found.",
        location_role="departure",
        country_code="RO",
        source_name="test-source",
        input_location_value="Bucharest",
        input_location_type="city",
        fallback_reason="test",
    )

    assert result is None


# This test keeps fallback value acceptance strict and rejects zero or non-numeric values.
def test_model_price_value_is_positive_rejects_zero_and_non_numeric_values():
    assert model_price_value_is_positive(1.2) is True
    assert model_price_value_is_positive("2.34") is True
    assert model_price_value_is_positive("0.00") is False
    assert model_price_value_is_positive(0) is False
    assert model_price_value_is_positive("not-a-number") is False


# This test keeps fallback raw evidence strict and requires a positive numeric quote.
def test_model_raw_text_has_positive_numeric_requires_positive_number():
    assert model_raw_text_has_positive_numeric("Current price 0.78 Measure USD/Liter") is True
    assert model_raw_text_has_positive_numeric("Current price 0.00 Measure USD/Liter") is False
    assert model_raw_text_has_positive_numeric("The price is not available.") is False


# This test rejects OpenAI outputs that contain a zero-valued price.
def test_extract_model_fuel_price_data_rejects_zero_price_from_openai():
    model = FakeModel(json.dumps({
        "found": True,
        "locationVerified": True,
        "lookupCountryCode": "RO",
        "fuelPriceData": {
            "fuelType": "kerosene",
            "value": "0.00",
            "currency": "USD",
            "unit": "per_liter",
            "rawText": "Current price 0.00 Measure USD/Liter",
        },
    }))
    result = extract_model_fuel_price_data(
        model,
        page_text="Current price 0.00 Measure USD/Liter",
        location_role="departure",
        country_code="RO",
        source_name="test-source",
        input_location_value="Bucharest",
        input_location_type="city",
        fallback_reason="test",
    )
    assert result is None


# This test supports the OpenAI Responses API path used by the runtime fallback client.
def test_extract_model_fuel_price_data_supports_openai_responses_client():
    model = FakeResponsesModel(openai_found_response("RO", 1.09))
    result = extract_model_fuel_price_data(
        model,
        page_text="Trusted page text with direct kerosene evidence.",
        location_role="departure",
        country_code="RO",
        source_name="test-source",
        input_location_value="Bucharest",
        input_location_type="city",
        fallback_reason="test",
    )

    assert result is not None
    assert result[0].value == 1.09
    assert model.responses.calls[0]["model"] == "gpt-test"


# This test keeps the fallback prompt clear when page text is missing.
def test_build_extraction_prompt_includes_reason_and_empty_page_text_message():
    prompt = build_extraction_prompt(
        page_text="",
        location_role="departure",
        country_code="RO",
        source_name="test-source",
        input_location_value="Bucharest",
        input_location_type="city",
        fallback_reason="test reason",
    )

    assert "Fallback reason: test reason" in prompt
    assert "Input location value: Bucharest" in prompt
    assert "No trusted source page text was available for this fallback call." in prompt


# This test strips script, style, and markup noise from HTML text.
def test_html_to_text_strips_script_style_and_tags():
    raw_html = """
    <style>.x { color: red; }</style>
    <script>console.log("ignore")</script>
    <div>Jet <b>fuel</b> price</div>
    """
    assert html_to_text(raw_html) == "Jet fuel price"


# This test keeps only safe and relevant fuel-table image URLs.
def test_extract_structured_price_table_image_urls_filters_safe_relevant_images():
    raw_html = """
    <img src="/jet-fuel-monitor.png" />
    <img src="http://localhost/jet-fuel-monitor.png" />
    <img src="https://example.com/logo.png" />
    <img src="https://example.com/fuel-price-analysis.jpg" />
    """
    image_urls = extract_structured_price_table_image_urls(raw_html, "https://example.com/report")

    assert image_urls == [
        "https://example.com/jet-fuel-monitor.png",
        "https://example.com/fuel-price-analysis.jpg",
    ]


# This test accepts country-slug source pages only when country and positive price signals exist.
def test_source_page_text_has_country_price_signal_requires_country_and_positive_price():
    assert source_page_text_has_country_price_signal(
        page_text="Japan Kerosene prices Current price 0.88 Measure USD/Liter",
        country_code="JP",
    ) is True
    assert source_page_text_has_country_price_signal(
        page_text="Kerosene prices Current price 0.88 Measure USD/Liter",
        country_code="JP",
    ) is False
    assert source_page_text_has_country_price_signal(
        page_text="Japan Kerosene prices Current price 0.00 Measure USD/Liter",
        country_code="JP",
    ) is False


# This test keeps zero price rejection strict even when other positive numbers exist (for example date fragments).
def test_source_page_text_has_country_price_signal_rejects_zero_current_price_with_date_noise():
    assert source_page_text_has_country_price_signal(
        page_text=(
            "Australia Kerosene prices, 27-Apr-2026 "
            "Current price 0.00 Measure USD/Liter Last update 2026-04-27"
        ),
        country_code="AU",
    ) is False


# This test maps OCR zone labels to the internal pricing-zone labels.
def test_normalize_structured_zone_label_maps_known_labels():
    assert normalize_structured_zone_label("Global/Jetfuelprice") == "Global / Jet fuel price"
    assert normalize_structured_zone_label("Middle East") == "Middle East"
    assert normalize_structured_zone_label("Unknown Label") == ""


# This test rebuilds OCR rows into the normalized reference-price text format.
def test_ocr_structured_price_table_text_reconstructs_rows(monkeypatch):
    def fake_engine(image_bytes: bytes):
        return [
            ("box", "Asia & Oceania"),
            ("box", "22%"),
            ("box", "433.29"),
            ("box", "181.98"),
            ("box", "1437.64"),
            ("box", "520.0"),
        ], None

    monkeypatch.setattr(page_fetcher_module, "get_rapidocr_engine", lambda: fake_engine)
    table_text = ocr_structured_price_table_text(b"fake-image-bytes")

    assert table_text == (
        "Asia & Oceania | 22% | 433.29 cts/gal | 181.98 $/bbl | 1437.64 $/t | 520.0 index value"
    )


# This test rebuilds rows from OCR tokens that include coordinates (the runtime RapidOCR shape).
def test_ocr_structured_price_table_text_reconstructs_rows_from_coordinate_tokens(monkeypatch):
    def fake_engine(image_bytes: bytes):
        return [
            [[[6.0, 228.0], [140.0, 228.0], [140.0, 250.0], [6.0, 250.0]], "Asia&Oceania", "0.99"],
            [[[390.0, 227.0], [430.0, 227.0], [430.0, 250.0], [390.0, 250.0]], "22%", "0.99"],
            [[[553.0, 227.0], [620.0, 227.0], [620.0, 250.0], [553.0, 250.0]], "433.43", "0.99"],
            [[[747.0, 227.0], [820.0, 227.0], [820.0, 250.0], [747.0, 250.0]], "182.04", "0.99"],
            [[[929.0, 224.0], [1020.0, 224.0], [1020.0, 250.0], [929.0, 250.0]], "1,438.11", "0.99"],
            [[[1144.0, 227.0], [1210.0, 227.0], [1210.0, 250.0], [1144.0, 250.0]], "520.1", "0.99"],
        ], None

    monkeypatch.setattr(page_fetcher_module, "get_rapidocr_engine", lambda: fake_engine)
    table_text = ocr_structured_price_table_text(b"fake-image-bytes")

    assert table_text == (
        "Asia & Oceania | 22% | 433.43 cts/gal | 182.04 $/bbl | 1438.11 $/t | 520.1 index value"
    )


# This test enforces the maximum download size for runtime fetches.
def test_read_limited_response_enforces_max_size():
    assert read_limited_response(FakeReadableResponse(b"12345"), 5) == b"12345"
    assert read_limited_response(FakeReadableResponse(b"123456"), 5) == b""


# This test keeps the prepared page text header rich enough for parsing and fallback.
def test_prepare_page_text_for_source_includes_context_header():
    source = build_source("src-globalpetrolprices", sourceName="Global Petrol Prices")
    prepared_text = prepare_page_text_for_source(
        source=source,
        fetch_url="https://example.com/romania/kerosene_prices/",
        raw_page_text=build_country_page_text("RO"),
        location_role="departure",
        location_value="Bucharest",
        location_type="city",
        country_code="RO",
    )

    assert "Source reference id: src-globalpetrolprices" in prepared_text
    assert "Requested country code: RO" in prepared_text
    assert "Resolved country names:" in prepared_text
    assert "Relevant extracted source text:" in prepared_text


# This test falls back to the leading text when no keyword window can be built.
def test_extract_keyword_windows_falls_back_when_no_keywords_match():
    window_text = extract_keyword_windows("abcdefghij", ["zzz"], fallback_limit=4)
    assert window_text == "abcd"


# This test keeps region hints even when the country code is not resolvable.
def test_zone_candidates_for_location_preserves_region_hint_for_unknown_country():
    zone_candidates = zone_candidates_for_location(
        country_code="ZZZ",
        location_value="Middle East",
        location_type="region",
    )
    assert zone_candidates == ["Middle East"]


# This test keeps zone mapping and country slug variants stable for known countries.
def test_zone_and_slug_helpers_cover_known_country_variants():
    saint_lucia_slugs = country_slug_candidates("LC")

    assert zone_from_region_value("Middle East") == "Middle East"
    assert primary_zone_for_country_code("US") == "North America"
    assert any("Saint_Lucia" in slug or "Saint%20Lucia" in slug for slug in saint_lucia_slugs)


# This test keeps country-to-zone mapping broad and geography-aware across multiple continents.
def test_primary_zone_for_country_code_covers_multiple_global_regions():
    assert primary_zone_for_country_code("RO") == "Europe & CIS"
    assert primary_zone_for_country_code("AU") == "Asia & Oceania"
    assert primary_zone_for_country_code("MX") == "Latin America & Caribbean"
    assert primary_zone_for_country_code("ZA") == "Africa"


# This test keeps extraction-model selection order stable across runtime keys.
def test_select_extraction_model_prefers_expected_runtime_priority():
    extractor_model = object()
    low_temp_model = object()
    answer_model = object()
    basic_model = object()

    assert select_extraction_model({"extractor": extractor_model, "low_temp": low_temp_model}) is extractor_model
    assert select_extraction_model({"low_temp": low_temp_model, "answer": answer_model}) is low_temp_model
    assert select_extraction_model({"answer": answer_model, "basic": basic_model}) is answer_model
    assert select_extraction_model({"basic": basic_model}) is basic_model


# This test rejects a missing page fetcher before the pipeline starts work.
def test_run_agent_requires_page_fetcher():
    with pytest.raises(RuntimeError):
        run_agent(
            models={},
            request=valid_request(),
            source_provider=StaticProvider([]),
            page_fetcher=None,
        )


# This test accepts both dict and model request inputs in runtime normalization.
def test_normalize_request_payload_accepts_dict_and_model():
    request_model = FuelPriceAgentRequest.model_validate(valid_request())
    dict_payload = normalize_request_payload(valid_request())
    model_payload = normalize_request_payload(request_model)

    assert dict_payload["policyRequestId"] == "PR-UNIT-001"
    assert model_payload["policyRequestId"] == "PR-UNIT-001"


# This test returns the expected runtime helper objects without loading network state.
def test_runtime_builders_return_expected_object_shapes():
    assert "extractor" in build_models()
    assert isinstance(build_provider(), JsonTrustedFuelPriceSourceProvider)
    assert isinstance(build_page_fetcher(), RuntimeTrustedFuelPricePageFetcher)


# This test loads a request from a JSON file path.
def test_cli_loader_reads_request_file(tmp_path):
    request_path = tmp_path / "request.json"
    request_path.write_text(json.dumps(valid_request()), encoding="utf-8")

    parser = build_runner_argument_parser("test")
    args = parser.parse_args(["--request-file", str(request_path)])
    loaded_request = load_request_from_cli_args(args)

    assert loaded_request["policyRequestId"] == "PR-UNIT-001"


# This test returns the first prepared page produced by the source fetcher flow.
def test_fetch_source_pages_returns_first_prepared_page(monkeypatch):
    source = build_source("generic-source", sourceUrl="https://example.com/report")
    fetcher = SimpleNamespace(
        fetch_page_html=lambda url: "<html>ok</html>",
        fetch_binary_content=lambda url: b"",
        _ocr_cache={},
    )

    monkeypatch.setattr(page_fetcher_module, "html_to_text", lambda raw_html: "raw page text")
    monkeypatch.setattr(page_fetcher_module, "augment_page_text_with_structured_rows", lambda **kwargs: "augmented text")
    monkeypatch.setattr(page_fetcher_module, "prepare_page_text_for_source", lambda **kwargs: "prepared text")

    pages = fetch_source_pages(
        fetcher=fetcher,
        source=source,
        location_role="departure",
        location_value="Bucharest",
        location_type="city",
        country_code="RO",
    )

    assert len(pages) == 1
    assert pages[0].pageText == "prepared text"
    assert pages[0].sourceUrl == "https://example.com/report"


# This test drops fetched pages when no prepared text remains after trimming.
def test_fetch_source_pages_skips_blank_prepared_text(monkeypatch):
    source = build_source("generic-source", sourceUrl="https://example.com/report")
    fetcher = SimpleNamespace(
        fetch_page_html=lambda url: "<html>ok</html>",
        fetch_binary_content=lambda url: b"",
        _ocr_cache={},
    )

    monkeypatch.setattr(page_fetcher_module, "html_to_text", lambda raw_html: "raw page text")
    monkeypatch.setattr(page_fetcher_module, "augment_page_text_with_structured_rows", lambda **kwargs: "augmented text")
    monkeypatch.setattr(page_fetcher_module, "prepare_page_text_for_source", lambda **kwargs: "")

    pages = fetch_source_pages(
        fetcher=fetcher,
        source=source,
        location_role="departure",
        location_value="Bucharest",
        location_type="city",
        country_code="RO",
    )

    assert pages == []


# This test rejects country-slug source pages when prepared text has no usable country price signal.
def test_fetch_source_pages_skips_generic_country_slug_page_text(monkeypatch):
    source = build_source("src-globalpetrolprices", sourceUrl="https://www.globalpetrolprices.com/")
    fetcher = SimpleNamespace(
        fetch_page_html=lambda url: "<html>ok</html>",
        fetch_binary_content=lambda url: b"",
        _ocr_cache={},
    )

    monkeypatch.setattr(page_fetcher_module, "html_to_text", lambda raw_html: "raw page text")
    monkeypatch.setattr(page_fetcher_module, "augment_page_text_with_structured_rows", lambda **kwargs: "augmented text")
    monkeypatch.setattr(
        page_fetcher_module,
        "prepare_page_text_for_source",
        lambda **kwargs: "Source text with no country and no numeric fuel price signal.",
    )

    pages = fetch_source_pages(
        fetcher=fetcher,
        source=source,
        location_role="departure",
        location_value="Tokyo",
        location_type="city",
        country_code="JP",
    )

    assert pages == []


# This test reuses the HTML cache inside the runtime page fetcher.
def test_runtime_page_fetcher_reuses_html_cache(monkeypatch):
    fetcher = RuntimeTrustedFuelPricePageFetcher()
    downloaded_urls: list[str] = []

    monkeypatch.setattr(
        fetcher,
        "_download_url_bytes",
        lambda url: downloaded_urls.append(url) or b"<html>cached</html>",
    )

    assert fetcher.fetch_page_html("https://example.com/report") == "<html>cached</html>"
    assert fetcher.fetch_page_html("https://example.com/report") == "<html>cached</html>"
    assert downloaded_urls == ["https://example.com/report"]


# This test reuses the binary cache inside the runtime page fetcher.
def test_runtime_page_fetcher_reuses_binary_cache(monkeypatch):
    fetcher = RuntimeTrustedFuelPricePageFetcher()
    downloaded_urls: list[str] = []

    monkeypatch.setattr(
        fetcher,
        "_download_url_bytes",
        lambda url: downloaded_urls.append(url) or b"binary",
    )

    assert fetcher.fetch_binary_content("https://example.com/table.png") == b"binary"
    assert fetcher.fetch_binary_content("https://example.com/table.png") == b"binary"
    assert downloaded_urls == ["https://example.com/table.png"]


# This test keeps deterministic extraction priority on direct country prices before regional prices.
def test_extract_deterministic_fuel_price_data_prefers_country_price_before_region_price():
    source = build_source("src-globalpetrolprices")
    page = build_page(
        source=source,
        country_code="RO",
        location_role="departure",
        page_text=build_country_page_text("RO") + "\n" + build_zone_reference_text(),
    )
    input_location = SimpleNamespace(value="Bucharest", type="city")

    fuel_price_data = extract_deterministic_fuel_price_data(page, input_location)

    assert fuel_price_data.value == COUNTRY_PRICE_BY_CODE["RO"]
    assert fuel_price_data.unit == "per_liter"
