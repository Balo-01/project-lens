from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


RiskSeverity = Literal[
    "low",
    "medium",
    "high",
    "critical",
    "unknown",
]

RiskCategory = Literal[
    "disease_outbreak",
    "epidemic",
    "pandemic",
    "vaccination",
    "travel_health_notice",
    "public_health_alert",
    "environmental_health",
    "general_health_guidance",
    "unknown",
]


class TravelLocation(BaseModel):
    value: str = Field(..., description="Destination / arrival location")
    type: Optional[str] = Field(default=None, description="city, country, region etc.")
    countryCode: Optional[str] = Field(default=None, description="ISO country code if available")

    @field_validator("value")
    @classmethod
    def validate_location_value(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("arrivalLocation.value is required")
        return value


class TrustedSource(BaseModel):
    name: str
    url: str

    type: Optional[str] = None
    primaryRiskArea: Optional[str] = None
    credibility: Optional[str] = None
    priority: Optional[str] = None
    dataFormat: Optional[str] = None
    confidenceScore: Optional[int] = None
    access: Optional[str] = None
    coverage: Optional[str] = None
    dataProvided: Optional[str] = None
    scrapingMethod: Optional[str] = None
    scrapingDifficulty: Optional[str] = None
    updateFrequency: Optional[str] = None
    useCase: Optional[str] = None
    notes: Optional[str] = None
    scrapingSuitability: Optional[str] = None
    legalTosRisk: Optional[str] = None
    role: Optional[str] = None
    generated: bool = False
    countrySpecific: bool = False

    @field_validator("name", "url")
    @classmethod
    def validate_required_string(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("source name and url are required")
        return value


class HealthRiskAgentRequest(BaseModel):
    policyRequestId: Optional[str] = None
    arrivalLocation: TravelLocation
    trustedSources: Optional[List[TrustedSource]] = None
    includeReferenceSources: bool = True
    includePaidSources: bool = False


class FetchedHealthSource(BaseModel):
    source: Dict[str, Any]
    url: str
    content: str = ""
    rawContent: Optional[str] = None
    statusCode: Optional[int] = None
    error: Optional[str] = None
    fetched: bool = False
    contentLength: Optional[int] = None
    responseTimeMs: Optional[float] = None


class HealthRiskEvidence(BaseModel):
    sourceName: str
    sourceUrl: str
    matchedKeywords: List[str] = Field(default_factory=list)
    snippet: Optional[str] = None


class HealthRiskSignal(BaseModel):
    title: str
    description: str
    category: RiskCategory = "unknown"
    severity: RiskSeverity = "unknown"
    location: str
    sourceName: str
    sourceUrl: str

    evidence: List[HealthRiskEvidence] = Field(default_factory=list)

    confidence: int = Field(default=0, ge=0, le=100)
    diseases: List[str] = Field(default_factory=list)
    matchedKeywords: List[str] = Field(default_factory=list)

    locationRelevance: int = Field(default=0, ge=0, le=100)
    detectedAt: Optional[str] = None
    sourceRole: Optional[str] = None

    fallback: bool = False
    countrySpecific: bool = False
    cdcDestinationParser: bool = False

    @field_validator(
        "title",
        "description",
        "location",
        "sourceName",
        "sourceUrl",
    )
    @classmethod
    def clean_text_fields(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value

    @field_validator("diseases", "matchedKeywords")
    @classmethod
    def deduplicate_string_lists(cls, values: List[str]) -> List[str]:
        seen = set()
        deduplicated: List[str] = []

        for item in values:
            normalized = str(item).strip()
            if not normalized:
                continue

            lowered = normalized.lower()
            if lowered in seen:
                continue

            seen.add(lowered)
            deduplicated.append(normalized)

        return deduplicated


class HealthRiskAgentState(BaseModel):
    request: Dict[str, Any] = Field(default_factory=dict)

    policyRequestId: Optional[str] = None
    arrivalLocation: str = ""
    countryCode: Optional[str] = None

    trustedSources: List[Dict[str, Any]] = Field(default_factory=list)
    sourcesUsed: List[Dict[str, Any]] = Field(default_factory=list)
    sourceSummary: Dict[str, Any] = Field(default_factory=dict)

    fetchSummary: Dict[str, Any] = Field(default_factory=dict)
    extractionSummary: Dict[str, Any] = Field(default_factory=dict)
    fallbackSummary: Dict[str, Any] = Field(default_factory=dict)

    fetchedSources: List[Dict[str, Any]] = Field(default_factory=list)
    extractedSignals: List[Dict[str, Any]] = Field(default_factory=list)
    normalizedSignals: List[Dict[str, Any]] = Field(default_factory=list)

    missingData: bool = False
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class HealthRiskAgentResponse(BaseModel):
    agent: str = "health_risks_agent"

    policyRequestId: Optional[str] = None
    location: str
    countryCode: Optional[str] = None

    signals: List[HealthRiskSignal] = Field(default_factory=list)
    sourcesUsed: List[Dict[str, Any]] = Field(default_factory=list)
    sourceSummary: Dict[str, Any] = Field(default_factory=dict)

    missingData: bool = False
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


def request_to_state(request: HealthRiskAgentRequest) -> HealthRiskAgentState:
    trusted_sources = (
        [source.model_dump() for source in request.trustedSources]
        if request.trustedSources
        else []
    )

    return HealthRiskAgentState(
        request=request.model_dump(),
        policyRequestId=request.policyRequestId,
        arrivalLocation=request.arrivalLocation.value,
        countryCode=request.arrivalLocation.countryCode,
        trustedSources=trusted_sources,
    )