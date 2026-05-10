from __future__ import annotations

import re
from copy import deepcopy
from typing import Any, Dict, List, Optional


HEALTH_SOURCE_CDC_TRAVEL_NOTICES: Dict[str, Any] = {
    "name": "CDC Travel Health Notices",
    "url": "https://wwwnc.cdc.gov/travel/notices",
    "type": "Government / Health Organization",
    "primaryRiskArea": "Health",
    "credibility": "High",
    "priority": "Core",
    "dataFormat": "HTML",
    "confidenceScore": 95,
    "access": "Open",
    "coverage": "Global",
    "dataProvided": (
        "Health risk levels, disease outbreaks, affected countries and "
        "travel health alerts"
    ),
    "scrapingMethod": "HTML scraping / structured parsing",
    "scrapingDifficulty": "Medium",
    "updateFrequency": "Event-based / frequent",
    "useCase": "Health risk scoring and destination alert generation",
    "notes": (
        "Structured alert levels and authoritative travel-health notices; "
        "strong direct input for destination health scoring."
    ),
    "scrapingSuitability": "Good",
    "legalTosRisk": "Low",
    "role": "Operational",
    "countrySpecific": False,
    "generated": False,
}


HEALTH_SOURCE_CDC_SAFETY_SECURITY: Dict[str, Any] = {
    "name": "CDC Safety and Security Overseas",
    "url": (
        "https://www.cdc.gov/yellow-book/hcp/environmental-hazards-risks/"
        "safety-and-security-overseas.html"
    ),
    "type": "Government / Health Organization",
    "primaryRiskArea": "Travel safety context",
    "credibility": "High",
    "priority": "Enrichment",
    "dataFormat": "HTML",
    "confidenceScore": 58,
    "access": "Open",
    "coverage": "Global",
    "dataProvided": (
        "General travel safety guidance, health precautions and situational "
        "awareness recommendations"
    ),
    "scrapingMethod": "Reference only / manual review",
    "scrapingDifficulty": "N/A",
    "updateFrequency": "Static / periodic updates",
    "useCase": "Background policy and contextual rules for analyst guidance",
    "notes": (
        "Useful as trusted reference content, but not an operational alert feed "
        "and not suitable for automated scoring ingestion."
    ),
    "scrapingSuitability": "Limited",
    "legalTosRisk": "Low",
    "role": "Reference",
    "countrySpecific": False,
    "generated": False,
}


HEALTH_SOURCE_CDC_YELLOW_BOOK: Dict[str, Any] = {
    "name": "CDC Yellow Book",
    "url": "https://www.cdc.gov/yellow-book/index.html",
    "type": "Government / Health Organization",
    "primaryRiskArea": "Health reference",
    "credibility": "High",
    "priority": "Enrichment",
    "dataFormat": "HTML",
    "confidenceScore": 55,
    "access": "Open",
    "coverage": "Global",
    "dataProvided": (
        "Travel health guidelines, disease information, vaccination and "
        "prevention recommendations"
    ),
    "scrapingMethod": "Reference only / manual extraction",
    "scrapingDifficulty": "N/A",
    "updateFrequency": "Static / periodic updates",
    "useCase": "Reference knowledge for rule design and analyst context",
    "notes": (
        "Excellent medical reference, but static and non-event-driven; should "
        "support policy logic rather than live alerting."
    ),
    "scrapingSuitability": "Limited",
    "legalTosRisk": "Low",
    "role": "Reference",
    "countrySpecific": False,
    "generated": False,
}


HEALTH_SOURCE_ECDC: Dict[str, Any] = {
    "name": "ECDC",
    "url": "https://www.ecdc.europa.eu/en",
    "type": "EU Agency",
    "primaryRiskArea": "Health",
    "credibility": "High",
    "priority": "Supporting",
    "dataFormat": "Dashboards / reports / datasets",
    "confidenceScore": 86,
    "access": "Open",
    "coverage": "EU / regional",
    "dataProvided": (
        "Infectious disease surveillance data, risk maps, epidemiological "
        "reports and regional outbreaks"
    ),
    "scrapingMethod": "Datasets / dashboards / HTML",
    "scrapingDifficulty": "Medium",
    "updateFrequency": "Periodic / frequent",
    "useCase": "Regional health modeling and outbreak context",
    "notes": (
        "High-value European disease-surveillance source; better for regional "
        "monitoring than for direct destination alerting."
    ),
    "scrapingSuitability": "Good",
    "legalTosRisk": "Low",
    "role": "Operational",
    "countrySpecific": False,
    "generated": False,
}


HEALTH_SOURCE_INTERNATIONAL_SOS: Dict[str, Any] = {
    "name": "International SOS",
    "url": "https://www.internationalsos.com/",
    "type": "Private health and security services platform",
    "primaryRiskArea": "Health / Security / Travel Risk",
    "credibility": "Medium",
    "priority": "Enrichment",
    "dataFormat": "Portal / web content",
    "confidenceScore": 78,
    "access": "Paid / member",
    "coverage": "Global",
    "dataProvided": (
        "Security briefings, travel risk updates, health alerts and crisis "
        "insights"
    ),
    "scrapingMethod": "Portal / licensed access",
    "scrapingDifficulty": "Hard",
    "updateFrequency": "Frequent / real-time",
    "useCase": "Commercial health and security enrichment for traveler support workflows",
    "notes": (
        "Valuable professional source, but not a public open feed and therefore "
        "better positioned as gated enrichment."
    ),
    "scrapingSuitability": "Limited",
    "legalTosRisk": "Medium",
    "role": "Enrichment",
    "countrySpecific": False,
    "generated": False,
}


DEFAULT_HEALTH_SOURCES: List[Dict[str, Any]] = [
    HEALTH_SOURCE_CDC_TRAVEL_NOTICES,
    HEALTH_SOURCE_CDC_SAFETY_SECURITY,
    HEALTH_SOURCE_CDC_YELLOW_BOOK,
    HEALTH_SOURCE_ECDC,
    HEALTH_SOURCE_INTERNATIONAL_SOS,
]


COUNTRY_NAME_ALIASES = {
    "japonia": "Japan",
    "japan": "Japan",
    "brazilia": "Brazil",
    "brazil": "Brazil",
    "romania": "Romania",
    "românia": "Romania",
    "germania": "Germany",
    "germany": "Germany",
    "franta": "France",
    "franța": "France",
    "france": "France",
    "norvegia": "Norway",
    "norway": "Norway",
    "suedia": "Sweden",
    "sweden": "Sweden",
    "finlanda": "Finland",
    "finland": "Finland",
    "danemarca": "Denmark",
    "denmark": "Denmark",
    "elvetia": "Switzerland",
    "elveția": "Switzerland",
    "switzerland": "Switzerland",
    "austria": "Austria",
    "belgia": "Belgium",
    "belgium": "Belgium",
    "olanda": "Netherlands",
    "netherlands": "Netherlands",
    "spania": "Spain",
    "spain": "Spain",
    "italia": "Italy",
    "italy": "Italy",
    "portugalia": "Portugal",
    "portugal": "Portugal",
    "grecia": "Greece",
    "greece": "Greece",
    "marea britanie": "United Kingdom",
    "regatul unit": "United Kingdom",
    "united kingdom": "United Kingdom",
    "uk": "United Kingdom",
    "sua": "United States",
    "statele unite": "United States",
    "united states": "United States",
    "usa": "United States",
    "america": "United States",
    "mexic": "Mexico",
    "mexico": "Mexico",
    "china": "China",
    "india": "India",
    "tailanda": "Thailand",
    "thailand": "Thailand",
    "malaysia": "Malaysia",
    "indonezia": "Indonesia",
    "indonesia": "Indonesia",
    "vietnam": "Vietnam",
    "filipine": "Philippines",
    "philippines": "Philippines",
    "coreea de sud": "South Korea",
    "south korea": "South Korea",
    "kenya": "Kenya",
    "uganda": "Uganda",
    "nigeria": "Nigeria",
    "ghana": "Ghana",
    "haiti": "Haiti",
    "congo": "Democratic Republic of the Congo",
    "republica democrata congo": "Democratic Republic of the Congo",
    "republica democrată congo": "Democratic Republic of the Congo",
    "brazilia": "Brazil",
}


CDC_DESTINATION_SLUG_OVERRIDES = {
    "Democratic Republic of the Congo": "democratic-republic-of-the-congo",
    "United States": "united-states",
    "United Kingdom": "united-kingdom",
    "South Korea": "south-korea",
}


def get_default_health_sources() -> List[Dict[str, Any]]:
    return deepcopy(DEFAULT_HEALTH_SOURCES)


def normalize_location_name(location: str) -> str:
    cleaned = str(location or "").strip()

    if not cleaned:
        return ""

    cleaned = re.sub(r"\s+", " ", cleaned)
    lowered = cleaned.lower()

    return COUNTRY_NAME_ALIASES.get(lowered, cleaned.title())


def build_cdc_country_slug(location: str) -> str:
    normalized_location = normalize_location_name(location)

    if normalized_location in CDC_DESTINATION_SLUG_OVERRIDES:
        return CDC_DESTINATION_SLUG_OVERRIDES[normalized_location]

    slug = normalized_location.lower()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"\s+", "-", slug.strip())
    slug = re.sub(r"-+", "-", slug)

    return slug


def build_cdc_country_source(location: str) -> Dict[str, Any]:
    normalized_location = normalize_location_name(location)
    slug = build_cdc_country_slug(normalized_location)

    return {
        "name": f"CDC Travelers Health - {normalized_location}",
        "url": f"https://wwwnc.cdc.gov/travel/destinations/traveler/none/{slug}",
        "type": "Government / Health Organization",
        "primaryRiskArea": "Health",
        "credibility": "High",
        "priority": "Core",
        "dataFormat": "HTML",
        "confidenceScore": 98,
        "access": "Open",
        "coverage": "Country-specific",
        "dataProvided": (
            "Destination-specific vaccine guidance, disease risks, travel "
            "health notices and prevention recommendations"
        ),
        "scrapingMethod": "HTML scraping / CDC destination page parsing",
        "scrapingDifficulty": "Medium",
        "updateFrequency": "Periodic / event-based",
        "useCase": "Destination-specific health risk extraction",
        "notes": (
            "Dynamically generated CDC Travelers Health destination page for "
            "the requested arrival location."
        ),
        "scrapingSuitability": "Good",
        "legalTosRisk": "Low",
        "role": "Operational",
        "generated": True,
        "countrySpecific": True,
    }


def add_country_specific_sources(
    sources: List[Dict[str, Any]],
    location: str,
) -> List[Dict[str, Any]]:
    if not location:
        return sources

    country_source = build_cdc_country_source(location)

    existing_urls = {
        source.get("url")
        for source in sources
        if source.get("url")
    }

    if country_source["url"] in existing_urls:
        return sources

    return [country_source, *sources]


def normalize_source(source: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "name": source.get("name") or source.get("sourceName") or "",
        "url": source.get("url") or source.get("sourceUrl") or "",
        "type": source.get("type"),
        "primaryRiskArea": source.get("primaryRiskArea"),
        "credibility": source.get("credibility"),
        "priority": source.get("priority"),
        "dataFormat": source.get("dataFormat"),
        "confidenceScore": source.get("confidenceScore"),
        "access": source.get("access"),
        "coverage": source.get("coverage"),
        "dataProvided": source.get("dataProvided"),
        "scrapingMethod": source.get("scrapingMethod"),
        "scrapingDifficulty": source.get("scrapingDifficulty"),
        "updateFrequency": source.get("updateFrequency"),
        "useCase": source.get("useCase"),
        "notes": source.get("notes"),
        "scrapingSuitability": source.get("scrapingSuitability"),
        "legalTosRisk": source.get("legalTosRisk"),
        "role": source.get("role"),
        "generated": bool(source.get("generated", False)),
        "countrySpecific": bool(source.get("countrySpecific", False)),
    }


def is_health_related_source(source: Dict[str, Any]) -> bool:
    searchable_fields = [
        source.get("name"),
        source.get("type"),
        source.get("primaryRiskArea"),
        source.get("dataProvided"),
        source.get("useCase"),
        source.get("notes"),
    ]

    joined = " ".join(str(value).lower() for value in searchable_fields if value)

    health_terms = [
        "health",
        "medical",
        "disease",
        "infectious",
        "vaccination",
        "vaccine",
        "epidemiological",
        "outbreak",
        "public health",
        "travel",
    ]

    return any(term in joined for term in health_terms)


def is_operational_source(source: Dict[str, Any]) -> bool:
    role = str(source.get("role", "")).lower()
    suitability = str(source.get("scrapingSuitability", "")).lower()
    access = str(source.get("access", "")).lower()

    if "paid" in access or "member" in access:
        return False

    if role == "operational":
        return True

    return suitability in {"good", "excellent"}


def get_health_sources(
    trusted_sources: Optional[List[Dict[str, Any]]] = None,
    include_reference_sources: bool = True,
    include_paid_sources: bool = False,
) -> List[Dict[str, Any]]:
    raw_sources = trusted_sources if trusted_sources else get_default_health_sources()

    normalized_sources = [
        normalize_source(source)
        for source in raw_sources
        if source
    ]

    health_sources = [
        source
        for source in normalized_sources
        if is_health_related_source(source)
    ]

    if not include_reference_sources:
        health_sources = [
            source
            for source in health_sources
            if is_operational_source(source)
        ]

    if not include_paid_sources:
        health_sources = [
            source
            for source in health_sources
            if "paid" not in str(source.get("access", "")).lower()
            and "member" not in str(source.get("access", "")).lower()
        ]

    return sort_sources_by_priority(health_sources)


def sort_sources_by_priority(sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    priority_rank = {
        "Core": 0,
        "Supporting": 1,
        "Enrichment": 2,
    }

    role_rank = {
        "Operational": 0,
        "Reference": 1,
        "Enrichment": 2,
    }

    return sorted(
        sources,
        key=lambda source: (
            priority_rank.get(str(source.get("priority")), 99),
            role_rank.get(str(source.get("role")), 99),
            -int(source.get("confidenceScore") or 0),
            str(source.get("name") or ""),
        ),
    )


def summarize_sources(sources: List[Dict[str, Any]]) -> Dict[str, Any]:
    confidence_values = [
        int(source.get("confidenceScore") or 0)
        for source in sources
    ]

    return {
        "total": len(sources),
        "core": len([s for s in sources if s.get("priority") == "Core"]),
        "supporting": len([s for s in sources if s.get("priority") == "Supporting"]),
        "enrichment": len([s for s in sources if s.get("priority") == "Enrichment"]),
        "countrySpecific": len([s for s in sources if s.get("countrySpecific")]),
        "generated": len([s for s in sources if s.get("generated")]),
        "openAccess": len([
            s for s in sources
            if str(s.get("access", "")).lower() == "open"
        ]),
        "paidOrMember": len([
            s for s in sources
            if "paid" in str(s.get("access", "")).lower()
            or "member" in str(s.get("access", "")).lower()
        ]),
        "averageConfidence": (
            round(sum(confidence_values) / len(confidence_values), 2)
            if confidence_values
            else 0
        ),
    }