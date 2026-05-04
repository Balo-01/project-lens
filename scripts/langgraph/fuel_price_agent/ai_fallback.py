from __future__ import annotations

import json
import re
from typing import Any

from pydantic import ValidationError

from .country_tools import (
    continent_label_for_country_code,
    country_name_candidates,
    is_resolvable_country_code,
    zone_candidates_for_location,
)
from .schemas import FuelPriceData, normalize_country_code

MAX_OPENAI_FALLBACK_ATTEMPTS = 3

# This prompt forces the fallback model to return a strict, safe JSON answer.
EXTRACTION_SYSTEM_PROMPT = """You extract kerosene fuel price evidence after deterministic web scraping has failed.

Return strict JSON only with this schema:
{
  "found": true | false,
  "locationVerified": true | false,
  "lookupCountryCode": "two-letter ISO country code or null",
  "verificationReason": "short reason or null",
  "fuelPriceData": {
    "fuelType": "kerosene",
    "value": "string | number",
    "currency": "string | null",
    "unit": "per_liter | per_gallon | per_tonne | unknown",
    "rawText": "string | null"
  }
}

Rules:
- You are called only after trusted runtime web scraping did not deterministically extract a value for this location.
- Prefer direct evidence from the provided trusted source page text when page text is present.
- If no trusted page text is available, or the country code is not resolvable, use the request location context only as a conservative fallback.
- Do not invent prices, currency, unit, source text, or country codes.
- Set found=true only when locationVerified=true and lookupCountryCode is a real ISO alpha-2 country code.
- If the input countryCode is unknown and the input location looks fake or cannot be resolved, set found=false.
- Do not use a regional or global reference price for an unverified city, airport, country, or country code.
- If the input countryCode is resolvable, use it as the primary geography anchor.
- When direct country price is missing, you may use a matching regional row only if the row matches one of the provided "Resolved pricing zones".
- If you cannot identify reliable kerosene or aviation jet fuel price evidence, set found=false.
- Extract only kerosene fuel price evidence.
- Treat direct aviation jet fuel reference pricing as valid kerosene evidence and normalize fuelType to "kerosene".
- Jet fuel, Jet A-1, aviation turbine fuel, and jet fuel reference-price/index language are acceptable evidence when a direct price is present.
- If the page contains only navigation, disclaimers, methodology, or unrelated diesel/gasoline content without a direct aviation jet fuel price, set found=false.
- The input countryCode can be ISO alpha-2 or ISO alpha-3.
- When the input country code is unknown but the location text clearly resolves to a real country, set locationVerified=true and lookupCountryCode to that real two-letter ISO country code.
- When the input country code is unknown and the location is fictional, ambiguous, or not a country/region you can verify, set found=false and locationVerified=false.
- If the source price is expressed per liter, USD/Liter, or USD per liter, use unit="per_liter".
- If the source price is expressed as cts/gal, cents/gal, or cents per gallon, use unit="per_gallon" and currency="US cents".
- If the source price is expressed only per barrel or $/bbl, use unit="unknown" and preserve the barrel quote in rawText.
- If the source price is expressed per metric ton, tonne, $/mt, or $/t, use unit="per_tonne".
- Do not produce final risk score, verification classification, or escalation decision.
- rawText must be the shortest supporting quote when page text is present; when no page text is present, use a concise explanation of the OpenAI fallback evidence basis.
- Do not return Asia, Europe, global, or other region rows just because the page has a price; the input location must be verified first.
"""

# Parse JSON from model text without failing on small wrappers.
def safe_json(text: str) -> dict[str, Any]:
    normalized_text = (text or "").strip()

    start = normalized_text.find("{")
    end = normalized_text.rfind("}")
    wrapped_json = normalized_text[start : end + 1] if start != -1 and end != -1 and end > start else ""

    for candidate_text in (normalized_text, wrapped_json):
        if not candidate_text:
            continue
        try:
            return json.loads(candidate_text)
        except Exception:
            continue

    return {}


# Call the configured fallback model 
def call_model(model: Any, *, system_prompt: str, user_text: str) -> str:
    if model is None:
        raise RuntimeError("Fuel Price Agent requires an extraction model.")

    if hasattr(model, "responses") and hasattr(getattr(model, "responses"), "create"):
        response = model.responses.create(
            model=model.model_name,
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text},
            ],
            temperature=getattr(model, "temperature", 0),
            max_output_tokens=getattr(model, "max_tokens", 1000),
            top_p=getattr(model, "top_p", 1.0),
        )
        return (getattr(response, "output_text", "") or "").strip()

    result = model.invoke(f"{system_prompt}\n\n{user_text}")
    return str(getattr(result, "content", result)).strip()


# Validate a country code suggested by the fallback model.
def normalize_model_lookup_country_code(value: Any) -> str | None:
    try:
        normalized_value = normalize_country_code(str(value or ""))
    except ValueError:
        return None

    if not is_resolvable_country_code(normalized_value):
        return None
    return normalized_value


# Accept normal boolean true and simple string true values.
def model_flag_is_true(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in {"true", "yes", "verified"}


# OpenAI evidence must resolve to a real country before it is trusted.
def model_lookup_matches_input_country(
    *,
    input_country_code: str,
    model_lookup_country_code: str | None,
) -> bool:
    if model_lookup_country_code is None:
        return False

    if not is_resolvable_country_code(input_country_code):
        return True

    return model_lookup_country_code == normalize_country_code(input_country_code)


# Accept only positive numeric price values from fallback output.
def model_price_value_is_positive(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return float(value) > 0

    normalized_value = str(value or "").strip().replace(",", "")
    if not normalized_value:
        return False

    try:
        return float(normalized_value) > 0
    except ValueError:
        return False


# Ensure raw evidence text keeps at least one positive numeric value.
def model_raw_text_has_positive_numeric(raw_text: Any) -> bool:
    raw_value = str(raw_text or "").strip()
    if not raw_value:
        return False

    for match in re.finditer(r"[0-9][0-9,]*(?:\.[0-9]+)?", raw_value):
        try:
            if float(match.group(0).replace(",", "")) > 0:
                return True
        except ValueError:
            continue
    return False


# Build the user prompt for one OpenAI fallback call.
def build_extraction_prompt(
    *,
    page_text: str,
    location_role: str,
    country_code: str,
    source_name: str,
    input_location_value: str | None = None,
    input_location_type: str | None = None,
    fallback_reason: str | None = None,
) -> str:
    normalized_page_text = (page_text or "").strip()
    page_text_block = normalized_page_text or "No trusted source page text was available for this fallback call."
    reason_text = fallback_reason or "Deterministic web scraping did not find a direct price for this location."
    resolved_country_names = country_name_candidates(country_code)
    resolved_geographic_region = continent_label_for_country_code(country_code)
    resolved_pricing_zones = zone_candidates_for_location(
        country_code=country_code,
        location_value=input_location_value or "",
        location_type=input_location_type or "",
    )

    return f"""Source name: {source_name}
Location role: {location_role}
Input location value: {input_location_value or ""}
Input location type: {input_location_type or ""}
Input country code: {country_code}
Resolved country names: {", ".join(resolved_country_names) if resolved_country_names else "unknown"}
Resolved geographic region: {resolved_geographic_region or "unknown"}
Resolved pricing zones: {", ".join(resolved_pricing_zones) if resolved_pricing_zones else "unknown"}
Fallback reason: {reason_text}

Trusted source page text:
{page_text_block}
"""


# Return structured fuel price data and the verified country code, or None if verification fails or no price is found.
def extract_model_fuel_price_data(
    model: Any,
    *,
    page_text: str,
    location_role: str,
    country_code: str,
    source_name: str,
    input_location_value: str | None = None,
    input_location_type: str | None = None,
    fallback_reason: str | None = None,
) -> tuple[FuelPriceData, str] | None:
    previous_attempt_issue = ""

    for _ in range(MAX_OPENAI_FALLBACK_ATTEMPTS):
        attempt_reason = fallback_reason or "Deterministic web scraping did not find a direct price for this location."
        if previous_attempt_issue:
            attempt_reason = (
                attempt_reason
                + " Previous attempt was invalid: "
                + previous_attempt_issue
                + ". Return found=false unless you can provide a positive numeric price (>0) and rawText with numeric evidence."
            )

        raw = call_model(
            model,
            system_prompt=EXTRACTION_SYSTEM_PROMPT,
            user_text=build_extraction_prompt(
                page_text=page_text,
                location_role=location_role,
                country_code=country_code,
                source_name=source_name,
                input_location_value=input_location_value,
                input_location_type=input_location_type,
                fallback_reason=attempt_reason,
            ),
        )
        parsed = safe_json(raw)
        if not bool(parsed.get("found")):
            previous_attempt_issue = "found=false"
            continue

        lookup_country_code = normalize_model_lookup_country_code(parsed.get("lookupCountryCode"))
        if not model_flag_is_true(parsed.get("locationVerified")):
            previous_attempt_issue = "locationVerified=false"
            continue

        if not model_lookup_matches_input_country(
            input_country_code=country_code,
            model_lookup_country_code=lookup_country_code,
        ):
            previous_attempt_issue = "lookupCountryCode mismatch"
            continue

        try:
            fuel_price_data = FuelPriceData.model_validate(parsed.get("fuelPriceData") or {})
        except ValidationError:
            previous_attempt_issue = "invalid fuelPriceData schema"
            continue

        if not model_price_value_is_positive(fuel_price_data.value):
            previous_attempt_issue = "price value is zero, negative, or non-numeric"
            continue

        return fuel_price_data, lookup_country_code

    return None
