from __future__ import annotations

import json
from typing import Any, Dict, Optional

from .pipeline import run_health_risk_pipeline
from .schemas import (
    HealthRiskAgentRequest,
    HealthRiskAgentResponse,
)


def validate_runner_request(
    request: Dict[str, Any],
) -> HealthRiskAgentRequest:
    """
    Validate and normalize incoming orchestrator request.
    """
    return HealthRiskAgentRequest(**request)


def execute_health_risk_agent(
    request: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Execute the full healthcare risk pipeline.

    This function is intended to be the main integration point used by:
    - orchestrators
    - workflow runners
    - tests
    - manual execution scripts
    """
    validated_request = validate_runner_request(request)

    response = run_health_risk_pipeline(
        validated_request.model_dump(),
    )

    validated_response = HealthRiskAgentResponse(**response)

    return validated_response.model_dump()


def call_health_risk_agent_with_request(
    request: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Public wrapper for orchestrator compatibility.

    Some existing agents expose a similarly named entrypoint.
    """
    return execute_health_risk_agent(request)


def call_health_risk_agent(
    *,
    arrival_location: str,
    country_code: Optional[str] = None,
    trusted_sources: Optional[list[dict[str, Any]]] = None,
    policy_request_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Convenience helper for manual execution and tests.
    """
    request_payload: Dict[str, Any] = {
        "policyRequestId": policy_request_id,
        "arrivalLocation": {
            "value": arrival_location,
            "type": "country",
            "countryCode": country_code,
        },
        "trustedSources": trusted_sources,
    }

    return execute_health_risk_agent(request_payload)


def pretty_print_response(
    response: Dict[str, Any],
) -> str:
    """
    Pretty-print JSON response for debugging/manual testing.
    """
    return json.dumps(
        response,
        indent=2,
        ensure_ascii=False,
    )


def run_manual_demo() -> Dict[str, Any]:
    """
    Lightweight manual execution helper.
    """
    return call_health_risk_agent(
        arrival_location="Brazil",
        country_code="BRA",
    )


if __name__ == "__main__":
    result = run_manual_demo()

    print(pretty_print_response(result))