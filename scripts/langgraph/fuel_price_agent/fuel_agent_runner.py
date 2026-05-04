from __future__ import annotations

from typing import Any, Mapping

from .schemas import FuelPriceAgentRequest


# Public entry point: receive one request and return one output.
def call_fuel_agent_with_request(*, request: FuelPriceAgentRequest | Mapping[str, Any]) -> dict[str, Any]:
    from .pipeline import run_agent
    from .runtime import (
        build_models,
        build_page_fetcher,
        build_provider,
        normalize_request_payload,
        validate_runtime_lock,
    )

    validate_runtime_lock()

    return run_agent(
        models=build_models(),
        request=normalize_request_payload(request),
        source_provider=build_provider(),
        page_fetcher=build_page_fetcher(),
    )
