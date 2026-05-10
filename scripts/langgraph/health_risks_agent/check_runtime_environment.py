from __future__ import annotations

import socket
from typing import Any, Dict, List
from urllib.parse import urlparse

from .provider import get_default_health_sources
from .runtime import (
    build_runtime_summary,
    get_default_timeout_seconds,
    get_max_fetch_sources,
    validate_runtime_environment,
)


def validate_health_sources() -> Dict[str, Any]:
    """
    Validate configured healthcare sources.
    """
    sources = get_default_health_sources()

    errors: List[str] = []
    warnings: List[str] = []

    validated_sources = []

    for source in sources:
        name = source.get("name")
        url = source.get("url")

        if not name:
            errors.append("A source is missing the 'name' field")
            continue

        if not url:
            errors.append(f"Source '{name}' is missing the 'url' field")
            continue

        parsed = urlparse(url)

        if parsed.scheme not in {"http", "https"}:
            warnings.append(
                f"Source '{name}' uses a non-standard URL scheme"
            )

        validated_sources.append({
            "name": name,
            "url": url,
            "domain": parsed.netloc,
            "priority": source.get("priority"),
            "role": source.get("role"),
        })

    return {
        "valid": len(errors) == 0,
        "totalSources": len(validated_sources),
        "sources": validated_sources,
        "errors": errors,
        "warnings": warnings,
    }


def check_dns_resolution(hostname: str) -> Dict[str, Any]:
    """
    Perform lightweight DNS resolution check.
    """
    try:
        resolved_ip = socket.gethostbyname(hostname)

        return {
            "hostname": hostname,
            "reachable": True,
            "resolvedIp": resolved_ip,
            "error": None,
        }

    except Exception as exc:
        return {
            "hostname": hostname,
            "reachable": False,
            "resolvedIp": None,
            "error": f"{type(exc).__name__}: {str(exc)}",
        }


def validate_network_dependencies() -> Dict[str, Any]:
    """
    Validate DNS/network access for healthcare providers.

    This does not fully fetch websites.
    It only validates that domains resolve.
    """
    sources = get_default_health_sources()

    seen_domains = set()
    checks = []

    for source in sources:
        url = source.get("url", "")

        parsed = urlparse(url)

        domain = parsed.netloc

        if not domain or domain in seen_domains:
            continue

        seen_domains.add(domain)

        checks.append(check_dns_resolution(domain))

    reachable = [
        item for item in checks
        if item.get("reachable")
    ]

    unreachable = [
        item for item in checks
        if not item.get("reachable")
    ]

    return {
        "totalDomains": len(checks),
        "reachableDomains": len(reachable),
        "unreachableDomains": len(unreachable),
        "checks": checks,
    }


def validate_runtime_limits() -> Dict[str, Any]:
    """
    Validate runtime limits and execution boundaries.
    """
    errors = []

    max_fetch_sources = get_max_fetch_sources()
    timeout_seconds = get_default_timeout_seconds()

    if max_fetch_sources > 25:
        errors.append(
            "maxFetchSources is too high and may overload public sources"
        )

    if timeout_seconds > 60:
        errors.append(
            "defaultTimeoutSeconds is unusually high"
        )

    return {
        "valid": len(errors) == 0,
        "maxFetchSources": max_fetch_sources,
        "defaultTimeoutSeconds": timeout_seconds,
        "errors": errors,
    }


def run_runtime_environment_check() -> Dict[str, Any]:
    """
    Run all runtime environment validations for the healthcare agent.
    """
    runtime_validation = validate_runtime_environment()

    source_validation = validate_health_sources()

    network_validation = validate_network_dependencies()

    limits_validation = validate_runtime_limits()

    valid = all([
        runtime_validation.get("valid"),
        source_validation.get("valid"),
        limits_validation.get("valid"),
    ])

    return {
        "valid": valid,
        "runtime": runtime_validation,
        "sources": source_validation,
        "network": network_validation,
        "limits": limits_validation,
        "summary": build_runtime_summary(),
    }


if __name__ == "__main__":
    import json

    result = run_runtime_environment_check()

    print(
        json.dumps(
            result,
            indent=2,
            ensure_ascii=False,
        )
    )