from __future__ import annotations

import logging
import re
import unicodedata
from typing import Iterable
from urllib.parse import quote

from .country_reference import (
    CONTINENT_CODE_OVERRIDES,
    CONTINENT_LABELS_BY_CODE,
    COUNTRY_DISPLAY_NAME_OVERRIDES,
    COUNTRY_NAME_ALIASES_BY_CODE,
    GLOBAL_REFERENCE_ZONE_LABEL,
    MIDDLE_EAST_ZONE_COUNTRY_CODES,
    NORTH_AMERICA_ZONE_COUNTRY_CODES,
    ZONE_LABEL_BY_REGION_INPUT,
)
from .schemas import normalize_country_code

# These prefixes create long official state names that sources often omit.
STATE_FORM_PREFIX_PATTERNS = (
    r"^(?:The\s+)?United Republic of\s+",
    r"^(?:The\s+)?Republic of\s+",
    r"^(?:The\s+)?State of\s+",
    r"^(?:The\s+)?Kingdom of\s+",
    r"^(?:The\s+)?Federated States of\s+",
    r"^(?:The\s+)?Bolivarian Republic of\s+",
    r"^(?:The\s+)?Plurinational State of\s+",
    r"^(?:The\s+)?Islamic Republic of\s+",
    r"^(?:The\s+)?Democratic Republic of\s+",
    r"^(?:The\s+)?People's Republic of\s+",
)


# Use alpha-2 internally when a known alpha-3 code is received.
def agent_country_code(country_code: str) -> str:
    try:
        return normalize_country_code(country_code)
    except ValueError:
        return (country_code or "").strip().upper()


# Remove duplicate strings while keeping the first order.
def dedupe_strings(values: Iterable[str]) -> list[str]:
    deduped_values: list[str] = []
    seen_values: set[str] = set()
    for value in values:
        if value in seen_values:
            continue

        seen_values.add(value)
        deduped_values.append(value)

    return deduped_values


# Normalize whitespace in one display name candidate.
def normalize_country_name_text(value: str) -> str:
    normalized_text = re.sub(r"\s+", " ", str(value or "").strip())
    normalized_text = re.sub(r"\.{2,}", ".", normalized_text)
    normalized_text = re.sub(r"\s+([,.])", r"\1", normalized_text)
    return normalized_text


# Remove accents while keeping the rest of the text readable.
def ascii_country_name(value: str) -> str:
    return (
        unicodedata.normalize("NFKD", str(value or ""))
        .encode("ascii", "ignore")
        .decode("ascii")
        .strip()
    )


# Remove common state-form prefixes to derive stable short names.
def strip_state_form_prefix(country_name: str) -> str | None:
    normalized_name = normalize_country_name_text(country_name)
    if not normalized_name:
        return None

    for prefix_pattern in STATE_FORM_PREFIX_PATTERNS:
        stripped_name = re.sub(prefix_pattern, "", normalized_name, flags=re.IGNORECASE).strip()
        if stripped_name and stripped_name != normalized_name:
            return stripped_name

    return None


# Build deterministic text variants for one known country name.
def country_name_text_variants(country_name: str) -> list[str]:
    normalized_name = normalize_country_name_text(country_name)
    if not normalized_name:
        return []

    variants: list[str] = [normalized_name]
    pending_variants = [normalized_name]
    seen_variants = {normalized_name}

    # Expand variants step by step so every derived form can create more safe forms.
    while pending_variants:
        current_variant = pending_variants.pop(0)
        derived_variants = [ascii_country_name(current_variant)]

        if "'" in current_variant:
            derived_variants.append(current_variant.replace("'", ""))

        if "." in current_variant:
            derived_variants.append(current_variant.replace(".", ""))

        if "&" in current_variant:
            derived_variants.append(re.sub(r"\s*&\s*", " and ", current_variant))

        if re.search(r"\band\b", current_variant, flags=re.IGNORECASE):
            derived_variants.append(re.sub(r"\s+and\s+", " & ", current_variant, flags=re.IGNORECASE))

        if re.search(r"\bSaint\.?\b", current_variant, flags=re.IGNORECASE):
            derived_variants.append(re.sub(r"\bSaint\.?\b", "St", current_variant, flags=re.IGNORECASE))
            derived_variants.append(re.sub(r"\bSaint\.?\b", "St.", current_variant, flags=re.IGNORECASE))

        if re.search(r"\bSt\.?(?=\s|$)", current_variant, flags=re.IGNORECASE):
            derived_variants.append(re.sub(r"\bSt\.?(?=\s|$)", "Saint", current_variant, flags=re.IGNORECASE))

        if "," in current_variant:
            leading_text, trailing_text = [part.strip() for part in current_variant.split(",", 1)]
            if leading_text and trailing_text:
                derived_variants.append(f"{trailing_text} {leading_text}")

        stripped_state_form = strip_state_form_prefix(current_variant)
        if stripped_state_form:
            derived_variants.append(stripped_state_form)

        for derived_variant in derived_variants:
            cleaned_variant = normalize_country_name_text(derived_variant)
            if not cleaned_variant or cleaned_variant in seen_variants:
                continue

            seen_variants.add(cleaned_variant)
            variants.append(cleaned_variant)
            pending_variants.append(cleaned_variant)

    return variants


# Collect standardized country display names from libraries when available.
def country_name_library_candidates(country_code: str) -> list[str]:
    normalized_country_code = agent_country_code(country_code)
    if not normalized_country_code:
        return []
    if not re.fullmatch(r"[A-Z]{2}", normalized_country_code):
        return []

    candidate_names: list[str] = []

    try:
        import pycountry
    except ImportError:
        pycountry = None

    if pycountry is not None:
        country = pycountry.countries.get(alpha_2=normalized_country_code)
        if country is not None:
            # Keep the most standard library names before adding manual text variants.
            for attribute_name in ("common_name", "name", "official_name"):
                attribute_value = getattr(country, attribute_name, None)
                if attribute_value:
                    candidate_names.append(str(attribute_value))

    try:
        import country_converter as coco
    except ImportError:
        coco = None

    if coco is not None:
        # Suppress converter warnings for unknown codes during normal agent flow.
        logging.getLogger("country_converter").setLevel(logging.CRITICAL)
        logging.getLogger("country_converter.country_converter").setLevel(logging.CRITICAL)
        country_converter = coco.CountryConverter()
        for target_name in ("name_short", "official"):
            try:
                converted_names = country_converter.convert(
                    names=[normalized_country_code],
                    src="ISO2",
                    to=target_name,
                    enforce_list=True,
                )
            except Exception:
                continue

            for converted_name in converted_names:
                normalized_name = normalize_country_name_text(str(converted_name or ""))
                if normalized_name and normalized_name.lower() != "not found":
                    candidate_names.append(normalized_name)

    return dedupe_strings(name for name in candidate_names if str(name).strip())


# Return likely country names for a two-letter country code.
def country_name_candidates(country_code: str) -> list[str]:
    normalized_country_code = agent_country_code(country_code)
    if not normalized_country_code:
        return []

    candidate_names: list[str] = []
    override_name = COUNTRY_DISPLAY_NAME_OVERRIDES.get(normalized_country_code)
    if override_name:
        candidate_names.append(override_name)

    # Start from explicit aliases, then enrich with library names when available.
    candidate_names.extend(COUNTRY_NAME_ALIASES_BY_CODE.get(normalized_country_code, ()))
    candidate_names.extend(country_name_library_candidates(normalized_country_code))

    return dedupe_strings(
        variant
        for candidate_name in candidate_names
        for variant in country_name_text_variants(candidate_name)
        if variant
    )


# Check if a country code can be mapped to a real country.
def is_resolvable_country_code(country_code: str) -> bool:
    normalized_country_code = agent_country_code(country_code)
    if not re.fullmatch(r"[A-Z]{2}", normalized_country_code):
        return False

    try:
        import pycountry  # type: ignore[import-not-found]
    except ImportError:
        pycountry = None

    if pycountry is not None and pycountry.countries.get(alpha_2=normalized_country_code):
        return True

    return (
        normalized_country_code in COUNTRY_DISPLAY_NAME_OVERRIDES
        or normalized_country_code in COUNTRY_NAME_ALIASES_BY_CODE
    )


# Return the continent label for a country code when known.
def continent_label_for_country_code(country_code: str) -> str | None:
    continent_code = continent_code_for_country_code(country_code)
    if continent_code is None:
        return None

    return CONTINENT_LABELS_BY_CODE.get(continent_code)


# Return the continent code for a country code when known.
def continent_code_for_country_code(country_code: str) -> str | None:
    normalized_country_code = agent_country_code(country_code)
    if not normalized_country_code:
        return None

    override_value = CONTINENT_CODE_OVERRIDES.get(normalized_country_code)
    if override_value is not None:
        return override_value

    try:
        import pycountry_convert  # type: ignore[import-not-found]
    except ImportError:
        pycountry_convert = None

    if pycountry_convert is None:
        return None

    try:
        return str(pycountry_convert.country_alpha2_to_continent_code(normalized_country_code)).upper()
    except Exception:
        return None


# Build possible pricing zones for a request location.
def zone_candidates_for_location(
    *,
    country_code: str,
    location_value: str,
    location_type: str,
) -> list[str]:
    zone_candidates: list[str] = []

    region_zone = zone_from_region_value(location_value) if location_type == "region" else None
    if region_zone:
        zone_candidates.append(region_zone)

    if not is_resolvable_country_code(country_code):
        return dedupe_strings(zone_candidates)

    country_zone = primary_zone_for_country_code(country_code)
    if country_zone:
        zone_candidates.append(country_zone)

    continent_label = continent_label_for_country_code(country_code)
    if continent_label:
        zone_candidates.append(continent_label)

    zone_candidates.append(GLOBAL_REFERENCE_ZONE_LABEL)
    return dedupe_strings(zone_candidates)


# Map a region input value to a known pricing zone.
def zone_from_region_value(location_value: str) -> str | None:
    normalized_value = re.sub(r"[^a-z0-9]+", " ", (location_value or "").strip().lower()).strip()
    if not normalized_value:
        return None

    return ZONE_LABEL_BY_REGION_INPUT.get(normalized_value)


# Find the main pricing zone for a known country code.
def primary_zone_for_country_code(country_code: str) -> str | None:
    normalized_country_code = agent_country_code(country_code)
    if not normalized_country_code:
        return None

    if normalized_country_code in MIDDLE_EAST_ZONE_COUNTRY_CODES:
        return "Middle East"

    continent_code = continent_code_for_country_code(normalized_country_code)
    if continent_code == "AF":
        return "Africa"
    if continent_code == "AS":
        return "Asia & Oceania"
    if continent_code == "EU":
        return "Europe & CIS"
    if continent_code == "OC":
        return "Asia & Oceania"
    if continent_code == "SA":
        return "Latin America & Caribbean"
    if continent_code == "NA":
        if normalized_country_code in NORTH_AMERICA_ZONE_COUNTRY_CODES:
            return "North America"
        return "Latin America & Caribbean"

    return None


# Build URL-safe slug variants for one country name.
def country_name_slug_variants(country_name: str) -> list[str]:
    normalized_name = (country_name or "").strip()
    if not normalized_name:
        return []

    raw_variants = {
        normalized_name,
        *country_name_text_variants(normalized_name),
    }

    slug_variants: list[str] = []
    for raw_variant in raw_variants:
        cleaned_variant = raw_variant.strip()
        if not cleaned_variant:
            continue

        slug_variants.extend(
            [
                quote(cleaned_variant, safe=""),
                quote(cleaned_variant.replace(" ", "_"), safe="_"),
                quote(cleaned_variant.replace(" ", "-"), safe="-"),
            ]
        )

    return dedupe_strings(slug_variants)


# Build possible country-page slug variants for one country.
def country_slug_candidates(country_code: str) -> list[str]:
    return dedupe_strings(
        slug
        for country_name in country_name_candidates(country_code)
        for slug in country_name_slug_variants(country_name)
    )
