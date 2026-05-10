from __future__ import annotations

import os
from typing import Any, Dict


HEALTH_RISK_AGENT_RUNTIME: Dict[str, Any] = {
    "agentName": "health_risks_agent",
    "displayName": "Health Risks Agent",
    "version": "0.1.0",
    "environment": os.getenv("ENVIRONMENT", "local"),
    "requiresNetwork": True,
    "supportsFallback": True,
    "supportsDeterministicExtraction": True,
    "maxFetchSources": 10,
    "maxPageContentBytes": 150_000,
    "defaultTimeoutSeconds": 12,
    "defaultUserAgent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0 Safari/537.36"
    ),
}


def get_runtime_config() -> Dict[str, Any]:
    """
    Return runtime configuration for the health risks agent.
    """
    return dict(HEALTH_RISK_AGENT_RUNTIME)


def get_agent_name() -> str:
    """
    Return canonical agent name.
    """
    return str(HEALTH_RISK_AGENT_RUNTIME["agentName"])


def get_environment() -> str:
    """
    Return current runtime environment.
    """
    return str(HEALTH_RISK_AGENT_RUNTIME["environment"])


def network_required() -> bool:
    """
    Whether this agent requires outbound network access.
    """
    return bool(HEALTH_RISK_AGENT_RUNTIME["requiresNetwork"])


def fallback_enabled() -> bool:
    """
    Whether AI fallback generation is enabled.
    """
    return bool(HEALTH_RISK_AGENT_RUNTIME["supportsFallback"])


def deterministic_extraction_enabled() -> bool:
    """
    Whether deterministic extraction logic is enabled.
    """
    return bool(
        HEALTH_RISK_AGENT_RUNTIME["supportsDeterministicExtraction"]
    )


def get_max_fetch_sources() -> int:
    """
    Maximum number of sources fetched during execution.
    """
    return int(HEALTH_RISK_AGENT_RUNTIME["maxFetchSources"])


def get_default_timeout_seconds() -> int:
    """
    Default HTTP timeout for source fetching.
    """
    return int(HEALTH_RISK_AGENT_RUNTIME["defaultTimeoutSeconds"])


def get_default_user_agent() -> str:
    """
    Default HTTP User-Agent used during source fetching.
    """
    return str(HEALTH_RISK_AGENT_RUNTIME["defaultUserAgent"])


def build_runtime_summary() -> Dict[str, Any]:
    """
    Build runtime summary useful for debugging, logs and tests.
    """
    return {
        "agentName": get_agent_name(),
        "environment": get_environment(),
        "requiresNetwork": network_required(),
        "supportsFallback": fallback_enabled(),
        "supportsDeterministicExtraction": (
            deterministic_extraction_enabled()
        ),
        "maxFetchSources": get_max_fetch_sources(),
        "defaultTimeoutSeconds": get_default_timeout_seconds(),
    }


def validate_runtime_environment() -> Dict[str, Any]:
    """
    Validate critical runtime assumptions.
    """
    errors = []

    if get_max_fetch_sources() <= 0:
        errors.append("maxFetchSources must be greater than 0")

    if get_default_timeout_seconds() <= 0:
        errors.append("defaultTimeoutSeconds must be greater than 0")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "summary": build_runtime_summary(),
    }