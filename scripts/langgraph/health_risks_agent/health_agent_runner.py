from __future__ import annotations

import json
from typing import Any, Dict, Optional

from pydantic import ValidationError

from .output_contract import build_error_response
from .pipeline import run_health_risk_pipeline
from .schemas import (
    HealthRiskAgentRequest,
    HealthRiskAgentResponse,
)


def extract_request_context(
    request: Dict[str, Any],
) -> tuple[Optional[str], str, Optional[str]]:
    """
    Best-effort extraction of request context for standardized error responses.

    This function must never raise because it is used when validation fails.
    """
    try:
        policy_request_id = request.get("policyRequestId")

        arrival_location = request.get("arrivalLocation") or {}

        if isinstance(arrival_location, dict):
            location = str(arrival_location.get("value") or "")
            country_code = arrival_location.get("countryCode")
        else:
            location = str(arrival_location or "")
            country_code = None

        return policy_request_id, location, country_code

    except Exception:
        return None, "", None


def format_validation_errors(exc: ValidationError) -> list[str]:
    """
    Convert Pydantic validation errors into readable error messages.
    """
    formatted_errors: list[str] = []

    for error in exc.errors():
        location = ".".join(str(item) for item in error.get("loc", []))
        message = error.get("msg", "Validation error")
        error_type = error.get("type", "unknown")

        if location:
            formatted_errors.append(
                f"{location}: {message} ({error_type})"
            )
        else:
            formatted_errors.append(
                f"{message} ({error_type})"
            )

    return formatted_errors or [str(exc)]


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

    This is the main integration point used by:
    - orchestrators
    - workflow runners
    - tests
    - manual execution scripts

    Invalid input or invalid output is returned through the standard
    Health Risks Agent output contract instead of raising exceptions to
    the caller.
    """
    policy_request_id, location, country_code = extract_request_context(request)

    try:
        validated_request = validate_runner_request(request)

    except ValidationError as exc:
        return build_error_response(
            errors=[
                "Invalid Health Risks Agent request payload.",
                *format_validation_errors(exc),
            ],
            policy_request_id=policy_request_id,
            location=location,
            country_code=country_code,
        )

    except Exception as exc:
        return build_error_response(
            errors=[
                "Unexpected error while validating Health Risks Agent request.",
                f"{type(exc).__name__}: {str(exc)}",
            ],
            policy_request_id=policy_request_id,
            location=location,
            country_code=country_code,
        )

    try:
        response = run_health_risk_pipeline(
            validated_request.model_dump(),
        )

        validated_response = HealthRiskAgentResponse(**response)

        return validated_response.model_dump()

    except ValidationError as exc:
        return build_error_response(
            errors=[
                "Health Risks Agent produced an invalid response payload.",
                *format_validation_errors(exc),
            ],
            policy_request_id=validated_request.policyRequestId,
            location=validated_request.arrivalLocation.value,
            country_code=validated_request.arrivalLocation.countryCode,
        )

    except Exception as exc:
        return build_error_response(
            errors=[
                "Unexpected error while executing Health Risks Agent.",
                f"{type(exc).__name__}: {str(exc)}",
            ],
            policy_request_id=validated_request.policyRequestId,
            location=validated_request.arrivalLocation.value,
            country_code=validated_request.arrivalLocation.countryCode,
        )


def call_health_risk_agent_with_request(
    request: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Public wrapper for orchestrator compatibility.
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