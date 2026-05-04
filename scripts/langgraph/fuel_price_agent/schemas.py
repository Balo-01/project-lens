from __future__ import annotations

import math
import re
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

# This type lists the supported request location types.
LocationType = Literal["city", "airport", "region", "country"]

# This type lists the two route roles handled by the agent.
LocationRole = Literal["departure", "arrival"]

# This type keeps every location result status explicit.
DataStatus = Literal["data_found", "data_not_found"]

# This type keeps the source method explicit in the output.
ExtractionMethod = Literal["webscraping", "openai", "webscraping & openai"]

# This type keeps fuel units stable in the output contract.
FuelUnit = Literal["per_liter", "per_gallon", "per_tonne", "unknown"]

# This type avoids empty strings in required text fields.
RequiredString = Annotated[str, StringConstraints(min_length=1)]


# Normalize country codes to alpha-2 when the alpha-3 code is known.
def normalize_country_code(value: str) -> str:
    normalized_value = (value or "").strip().upper()
    if re.fullmatch(r"[A-Z]{2}", normalized_value):
        return normalized_value

    if re.fullmatch(r"[A-Z]{3}", normalized_value):
        alpha_2_code = _country_alpha3_to_alpha2(normalized_value)
        return alpha_2_code or normalized_value

    raise ValueError("countryCode must be a two- or three-letter ISO 3166-1 code.")


# Convert a known ISO alpha-3 code to ISO alpha-2.
def _country_alpha3_to_alpha2(country_code: str) -> str | None:
    try:
        import pycountry  # type: ignore[import-not-found]
    except ImportError:
        return None

    country = pycountry.countries.get(alpha_3=country_code)
    if country is None:
        return None

    alpha_2_code = getattr(country, "alpha_2", None)
    return str(alpha_2_code).upper() if alpha_2_code else None


# Base model used by every request and response model.
class FuelPriceAgentBaseModel(BaseModel):
    # Reject unknown fields and trim string values automatically.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# Input location received by the Fuel Price Agent.
class LocationInput(FuelPriceAgentBaseModel):
    value: RequiredString
    type: LocationType
    countryCode: RequiredString

    # Normalize ISO alpha-2 and alpha-3 country codes.
    @field_validator("countryCode")
    @classmethod
    def normalize_country_code_value(_cls, value: str) -> str:
        # Keep one normalized country code format across the full request.
        return normalize_country_code(value)


# Travel date range received in the request.
class TravelDates(FuelPriceAgentBaseModel):
    startDate: date
    endDate: date

    # Ensure the end date is not before the start date.
    @model_validator(mode="after")
    def validate_date_order(self) -> "TravelDates":
        # Reject travel windows where endDate is earlier than startDate.
        if self.endDate < self.startDate:
            raise ValueError("endDate must be on or after startDate.")
        return self


# Full input contract for the Fuel Price Agent.
class FuelPriceAgentRequest(FuelPriceAgentBaseModel):
    policyRequestId: RequiredString
    departureLocation: LocationInput
    arrivalLocation: LocationInput
    travelDates: TravelDates


# Country-level lookup location used by the agent.
class LookupLocation(FuelPriceAgentBaseModel):
    type: Literal["country"] = "country"
    countryCode: RequiredString

    # Normalize ISO alpha-2 and alpha-3 country codes.
    @field_validator("countryCode")
    @classmethod
    def normalize_country_code_value(_cls, value: str) -> str:
        # Keep lookup country codes aligned with request normalization.
        return normalize_country_code(value)


# Fuel price value and the text that supports it.
class FuelPriceData(FuelPriceAgentBaseModel):
    fuelType: Literal["kerosene"] = "kerosene"
    value: str | float | int
    currency: str | None = None
    unit: FuelUnit = "unknown"
    rawText: str | None = None

    # Normalize source unit names to the output units.
    @field_validator("unit", mode="before")
    @classmethod
    def normalize_unit(_cls, value: Any) -> FuelUnit:
        # Map source unit variants to one stable output unit set.
        normalized_value = str(value or "").strip().lower()
        if normalized_value in {"per_liter", "per_gallon", "per_tonne", "unknown"}:
            return normalized_value  # type: ignore[return-value]

        if normalized_value in {"per_barrel", "per_bbl", "bbl", "$/bbl", "$ / bbl"}:
            return "unknown"

        if normalized_value in {"per_metric_ton", "per_metric_tonne", "$/mt", "$ / mt"}:
            return "per_tonne"

        if normalized_value in {"cts/gal", "cents/gal", "cent/gal", "us_cents_per_gallon"}:
            return "per_gallon"

        return "unknown"

    # Reject empty, boolean, or non-finite price values.
    @field_validator("value")
    @classmethod
    def validate_value(_cls, value: str | float | int) -> str | float | int:
        # Keep price values explicit and reject ambiguous scalar values.
        if isinstance(value, bool):
            raise ValueError("fuelPriceData.value must be a string or numeric price, not a boolean.")

        if isinstance(value, str):
            normalized_value = value.strip()
            if not normalized_value:
                raise ValueError("fuelPriceData.value must not be empty.")
            return normalized_value

        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("fuelPriceData.value must be finite.")

        return value


# One location result for departure or arrival.
class FuelPriceEvidence(FuelPriceAgentBaseModel):
    locationRole: LocationRole
    inputLocation: LocationInput
    fuelPriceData: FuelPriceData
    sourceReferences: list["SourceReference"] = Field(default_factory=list)
    status: DataStatus
    extractionMethod: ExtractionMethod
    retrievedAt: datetime
    reason: str | None = None


# Explicit output for a location with no reliable data.
class NotFoundLocation(FuelPriceAgentBaseModel):
    locationRole: LocationRole
    inputLocation: LocationInput
    status: Literal["data_not_found"] = "data_not_found"
    reason: str
    retrievedAt: datetime


# Trusted source metadata shown in the final output.
class SourceReference(FuelPriceAgentBaseModel):
    sourceReferenceId: str
    sourceName: str
    sourceUrl: str
    credibility: str = "unknown"
    confidenceScore: float


# Final output contract returned by the agent.
class FuelPriceAgentOutput(FuelPriceAgentBaseModel):
    agent: Literal["Fuel Price Agent"] = "Fuel Price Agent"
    policyRequestId: str
    travelDates: TravelDates
    fuelPriceEvidence: list[FuelPriceEvidence] = Field(default_factory=list)
    notFoundLocations: list[NotFoundLocation] = Field(default_factory=list)


# One approved source from the local allow-list.
class TrustedFuelPriceSource(FuelPriceAgentBaseModel):
    sourceReferenceId: str
    sourceName: str
    sourceUrl: str
    allowedFor: str | list[str] = Field(default_factory=lambda: ["Fuel Price Agent"])
    supportedLocationLevel: str | list[str] = "country"
    supportedFuelType: str | list[str] = "kerosene"
    sourceType: str
    primaryRiskArea: str
    credibility: str
    priority: int | str
    dataFormat: str
    confidenceScore: float
    access: str
    coverage: str | list[str] | dict[str, Any]
    dataProvided: str | list[str]
    scrapingMethod: str
    scrapingDifficulty: str
    updateFrequency: str
    useCase: str | list[str]
    notes: str
    scrapingSuitability: str
    legalTosRisk: str


# One fetched page prepared for extraction.
class TrustedFuelPricePage(FuelPriceAgentBaseModel):
    sourceReferenceId: str
    locationRole: LocationRole
    lookupLocation: LookupLocation
    pageText: str
    retrievedAt: datetime | None = None
    sourceName: str | None = None
    sourceUrl: str | None = None
    confidenceScore: float | None = None


# Container for all trusted fuel price sources.
class TrustedFuelPriceCatalog(FuelPriceAgentBaseModel):
    sources: list[TrustedFuelPriceSource] = Field(default_factory=list)
