from __future__ import annotations

import re

from .country_tools import country_name_candidates, zone_candidates_for_location
from .schemas import FuelPriceData

# This token matches one numeric price value.
NUMBER_VALUE_PATTERN = r"[0-9][0-9,]*(?:\.[0-9]+)?"

# It is used in patterns that are not already inside named groups, so it creates a capture group for the number.
NUMBER_PATTERN = rf"({NUMBER_VALUE_PATTERN})"

# These patterns find supported reference-price measurements and keep their source position.
REFERENCE_PRICE_MEASUREMENT_PATTERNS = (
    ("per_gallon", "US cents", re.compile(rf"(?P<value>{NUMBER_VALUE_PATTERN})\s*cts/gal", flags=re.IGNORECASE)),
    (
        "unknown",
        "USD",
        re.compile(rf"\$?\s*(?P<value>{NUMBER_VALUE_PATTERN})\s*(?:\$/bbl|/\s*bbl)", flags=re.IGNORECASE),
    ),
    (
        "per_tonne",
        "USD",
        re.compile(rf"\$?\s*(?P<value>{NUMBER_VALUE_PATTERN})\s*(?:\$/(?:mt|t)|/\s*(?:mt|t))", flags=re.IGNORECASE),
    ),
)

# These patterns detect global aviation fuel price context without binding to one site wording.
GLOBAL_REFERENCE_CONTEXT_PATTERNS = (
    re.compile(
        r"(?:global|world(?:wide)?)"
        r"[^\n]{0,120}"
        r"(?:jet|aviation)"
        r"[^\n]{0,120}"
        r"fuel"
        r"[^\n]{0,120}"
        r"(?:price|reference|index)"
        r"[^\n]{0,250}",
        flags=re.IGNORECASE,
    ),
    re.compile(
        r"(?:jet|aviation)\s*fuel\s*(?:price|reference(?:\s*price)?|index)"
        r"[^\n]{0,250}",
        flags=re.IGNORECASE,
    ),
)


# Convert a numeric text value into a float when possible.
def parse_numeric_value(value: str) -> float | None:
    normalized_value = (value or "").replace(",", "").strip()
    if not normalized_value:
        return None

    try:
        return float(normalized_value)
    except ValueError:
        return None


# Deterministic web scraping should ignore zero or negative values.
def is_usable_scraped_price(numeric_value: float | None) -> bool:
    return numeric_value is not None and numeric_value > 0


# Build one fuel price item from a single supported reference-price measurement token.
def build_reference_price_measurement_fuel_data(*, value: str, unit_name: str, currency: str, raw_text: str) -> FuelPriceData | None:
    numeric_value = parse_numeric_value(value)
    if not is_usable_scraped_price(numeric_value):
        return None

    return FuelPriceData(value=numeric_value, currency=currency, unit=unit_name, rawText=raw_text)


# Read the first supported reference-price measurement exactly in the order it appears in the text.
def extract_reference_price_fuel_data_in_source_order(raw_text: str) -> FuelPriceData | None:
    measurement_matches: list[tuple[int, str, str, str]] = []
    for unit_name, currency, pattern in REFERENCE_PRICE_MEASUREMENT_PATTERNS:
        for match in pattern.finditer(raw_text or ""):
            measurement_matches.append((match.start(), match.group("value"), unit_name, currency))

    # Keep the exact left-to-right order from the source text.
    for _, value, unit_name, currency in sorted(measurement_matches, key=lambda item: item[0]):
        fuel_price_data = build_reference_price_measurement_fuel_data(
            value=value,
            unit_name=unit_name,
            currency=currency,
            raw_text=raw_text.strip(),
        )
        if fuel_price_data is not None:
            return fuel_price_data

    return None


# Build fuel price data for USD per liter patterns.
def build_per_liter_fuel_price_data(value: str, *, raw_text: str) -> FuelPriceData | None:
    numeric_value = parse_numeric_value(value)
    if not is_usable_scraped_price(numeric_value):
        return None

    return FuelPriceData(value=numeric_value, currency="USD", unit="per_liter", rawText=raw_text)


# Extract country-level prices from current-price text.
def extract_country_table_fuel_price_data(page_text: str) -> FuelPriceData | None:
    patterns = [
        rf"Current price\s*{NUMBER_PATTERN}\s*Measure\s*(?:USD|U\.S\.\s*Dollar)\s*/\s*Liter",
        rf"USD\s*{NUMBER_PATTERN}\s*per\s*liter",
    ]

    for pattern in patterns:
        match = re.search(pattern, page_text, flags=re.IGNORECASE)
        if match is None:
            continue

        fuel_price_data = build_per_liter_fuel_price_data(match.group(1), raw_text=match.group(0).strip())
        if fuel_price_data is not None:
            return fuel_price_data

    return None


# Extract country-level prices from reconstructed chart rows.
def extract_country_chart_fuel_price_data(
    page_text: str,
    *,
    country_code: str,
) -> FuelPriceData | None:
    for country_name in country_name_candidates(country_code):
        escaped_country_name = re.escape(country_name).replace(r"\ ", r"\s+")
        match = re.search(
            rf"{escaped_country_name}\*?\s*\|\s*{NUMBER_PATTERN}\s*(?:USD|U\.S\.\s*Dollar)\s*/\s*Liter",
            page_text,
            flags=re.IGNORECASE,
        )
        if match is None:
            continue

        fuel_price_data = build_per_liter_fuel_price_data(match.group(1), raw_text=match.group(0).strip())
        if fuel_price_data is not None:
            return fuel_price_data

    return None


# Extract regional reference prices for one country.
def extract_zone_reference_price_fuel_data(
    page_text: str,
    *,
    country_code: str,
    location_value: str,
    location_type: str,
) -> FuelPriceData | None:
    zone_candidates = zone_candidates_for_location(
        country_code=country_code,
        location_value=location_value,
        location_type=location_type,
    )
    normalized_page_text = page_text.replace("\r", "")
    page_lines = [line.strip() for line in normalized_page_text.splitlines() if line.strip()]

    for zone_name in zone_candidates:
        lowered_zone_name = zone_name.lower()
        for line_index, line_text in enumerate(page_lines):
            if lowered_zone_name not in line_text.lower():
                continue

            # First check the matching line, then a short nearby segment.
            fuel_price_data = extract_reference_price_fuel_data_in_source_order(line_text)
            if fuel_price_data is not None:
                return fuel_price_data

            candidate_segment = " | ".join(page_lines[line_index : line_index + 3]).strip()
            fuel_price_data = extract_reference_price_fuel_data_in_source_order(candidate_segment)
            if fuel_price_data is not None:
                return fuel_price_data

        zone_match = re.search(
            rf"{re.escape(zone_name)}[\s\S]{{0,320}}",
            normalized_page_text,
            flags=re.IGNORECASE,
        )
        if zone_match is None:
            continue

        fuel_price_data = extract_reference_price_fuel_data_in_source_order(zone_match.group(0))
        if fuel_price_data is not None:
            return fuel_price_data

    return None


# Extract the global jet fuel reference price.
def extract_global_reference_price_fuel_data(page_text: str) -> FuelPriceData | None:
    for context_pattern in GLOBAL_REFERENCE_CONTEXT_PATTERNS:
        match = context_pattern.search(page_text)
        if match is None:
            continue

        fuel_price_data = extract_reference_price_fuel_data_in_source_order(match.group(0))
        if fuel_price_data is not None:
            return fuel_price_data

    return None


# Try all deterministic patterns before using the LLM.
def extract_deterministic_fuel_price_data(page, input_location) -> FuelPriceData | None:
    country_table_data = extract_country_table_fuel_price_data(page.pageText)
    if country_table_data is not None:
        return country_table_data

    country_chart_data = extract_country_chart_fuel_price_data(
        page.pageText,
        country_code=page.lookupLocation.countryCode,
    )
    if country_chart_data is not None:
        return country_chart_data

    zone_reference_price_data = extract_zone_reference_price_fuel_data(
        page.pageText,
        country_code=page.lookupLocation.countryCode,
        location_value=input_location.value,
        location_type=input_location.type,
    )
    if zone_reference_price_data is not None:
        return zone_reference_price_data

    return extract_global_reference_price_fuel_data(page.pageText)
