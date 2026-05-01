from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Protocol

from config.paths import DEFAULT_TRUSTED_FUEL_PRICE_SOURCES_PATH
from .country_tools import agent_country_code
from .schemas import (
    FuelPriceAgentRequest,
    TrustedFuelPriceCatalog,
    TrustedFuelPriceSource,
    normalize_country_code,
)


# Interface used by the pipeline to load trusted sources.
class TrustedFuelPriceSourceProvider(Protocol):
    # Return the trusted sources that match the request route.
    def get_sources(self, request: FuelPriceAgentRequest) -> list[TrustedFuelPriceSource]:
        ...


# JSON-backed trusted source provider.
class JsonTrustedFuelPriceSourceProvider:
    # Load and cache the trusted source catalog.
    def __init__(self, json_path: str | Path | None = None):
        self._json_path = Path(json_path) if json_path else DEFAULT_TRUSTED_FUEL_PRICE_SOURCES_PATH
        catalog = self._load_catalog(self._json_path)
        self._sources = list(catalog.sources)

    # Read and validate the trusted source catalog JSON.
    @staticmethod
    def _load_catalog(json_path: Path) -> TrustedFuelPriceCatalog:
        # Load catalog JSON and validate it with the source schema.
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        return TrustedFuelPriceCatalog.model_validate(payload)

    # Return the full trusted source catalog for tests or debug use.
    def get_source_catalog(self) -> list[TrustedFuelPriceSource]:
        return list(self._sources)

    # Return matching sources sorted by confidence score.
    def get_sources(self, request: FuelPriceAgentRequest) -> list[TrustedFuelPriceSource]:
        departure_country = normalize_country_code(request.departureLocation.countryCode)
        arrival_country = normalize_country_code(request.arrivalLocation.countryCode)
        route_countries = {departure_country, arrival_country}

        selected_sources = [
            source
            for source in self._sources
            if source_allowed_for_agent(source)
            and source_supports_location_level(source, "country")
            and source_supports_fuel_type(source, "kerosene")
            and source_covers_route(source, route_countries)
        ]
        return sorted(selected_sources, key=lambda source: float(source.confidenceScore), reverse=True)


# Normalize text or lists into comparable capability tokens.
def normalize_capability_set(value: str | list[str] | None) -> set[str]:
    if value is None:
        return set()

    raw_values = value if isinstance(value, list) else re.split(r"[,/;|]", str(value))
    normalized_values: set[str] = set()
    for raw_value in raw_values:
        normalized_value = re.sub(
            r"[^A-Z0-9]+",
            "_",
            str(raw_value).strip().upper(),
        ).strip("_")
        if normalized_value:
            normalized_values.add(normalized_value)

    return normalized_values


# Check if a source is allowed for this agent.
def source_allowed_for_agent(source: TrustedFuelPriceSource) -> bool:
    allowed_agents = normalize_capability_set(source.allowedFor)
    return "FUEL_PRICE_AGENT" in allowed_agents


# Check if a source supports the required lookup level.
def source_supports_location_level(
    source: TrustedFuelPriceSource,
    supported_location_level: str,
) -> bool:
    location_levels = normalize_capability_set(source.supportedLocationLevel)
    return supported_location_level.strip().upper() in location_levels


# Check if a source supports the required fuel type.
def source_supports_fuel_type(
    source: TrustedFuelPriceSource,
    supported_fuel_type: str,
) -> bool:
    fuel_types = normalize_capability_set(source.supportedFuelType)
    return supported_fuel_type.strip().upper() in fuel_types


# Normalize one coverage token to GLOBAL or an agent country code.
def normalize_coverage_token(value: object) -> str:
    raw_value = str(value or "").strip().upper()
    if raw_value.lower().startswith("global"):
        return "GLOBAL"

    try:
        return normalize_country_code(raw_value)
    except ValueError:
        return raw_value


# Normalize source coverage into comparable tokens.
def normalize_coverage_set(coverage: str | list[str] | dict | None) -> set[str]:
    if coverage is None:
        return set()
    if isinstance(coverage, list):
        return {normalize_coverage_token(item) for item in coverage}
    if isinstance(coverage, dict):
        return {normalize_coverage_token(key) for key in coverage.keys()}

    raw = str(coverage).strip()
    if not raw:
        return set()

    tokens = re.split(r"[,/;|]", raw)
    return {normalize_coverage_token(token) for token in tokens if token.strip()}


# Check if a source coverage matches at least one route country.
def source_covers_route(source: TrustedFuelPriceSource, route_countries: set[str]) -> bool:
    coverage_values = normalize_coverage_set(source.coverage)
    if not coverage_values:
        return True
    if "GLOBAL" in coverage_values:
        return True
    return bool(coverage_values.intersection(route_countries))


# Check if one source can be used for one normalized request country.
def source_applies_to_country(source: TrustedFuelPriceSource, country_code: str) -> bool:
    normalized_country_code = agent_country_code(country_code)
    coverage_values = normalize_coverage_set(source.coverage)
    if not coverage_values:
        return True

    return "GLOBAL" in coverage_values or normalized_country_code in coverage_values
