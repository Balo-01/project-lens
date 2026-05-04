from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Mapping
from importlib import metadata

from dotenv import load_dotenv

from .page_fetcher import RuntimeTrustedFuelPricePageFetcher
from .provider import JsonTrustedFuelPriceSourceProvider
from .schemas import FuelPriceAgentRequest

# Load the project .env file when the agent module is imported.
PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env", override=True)

# Locked package versions used to keep scraping behavior consistent between machines.
FUEL_AGENT_LOCKED_VERSIONS: dict[str, str] = {
    "openai": "2.33.0",
    "pydantic": "2.13.3",
    "python-dotenv": "1.2.2",
    "requests": "2.33.1",
    "pycountry": "26.2.16",
    "country-converter": "1.3.2",
    "pycountry-convert": "0.7.2",
    "rapidocr-onnxruntime": "1.2.3",
    "onnxruntime": "1.25.1",
    "tiktoken": "0.12.0",
}


# Return platform-aware locked versions for this interpreter runtime.
def locked_versions_for_current_runtime() -> dict[str, str]:
    locked_versions = dict(FUEL_AGENT_LOCKED_VERSIONS)
    # Docker image uses Python 3.10 where ONNX Runtime 1.25.1 wheels are unavailable.
    if sys.version_info < (3, 11):
        locked_versions["onnxruntime"] = "1.23.2"
    return locked_versions


# OpenAI fallback wrapper used only when web scraping fails.
class OpenAIFallbackModel:
    # Store model settings and the OpenAI client cache.
    def __init__(self) -> None:
        self._client = None
        self._config_loaded = False
        self._model_name = ""
        self._temperature = 0
        self._max_tokens = 1000
        self._top_p = 1.0

    # Load model settings only when fallback is actually needed.
    def _load_config(self) -> None:
        if self._config_loaded:
            return

        from config.config import LowTempModelConfig

        self._model_name = LowTempModelConfig.MODEL
        self._temperature = LowTempModelConfig.TEMPERATURE
        self._max_tokens = LowTempModelConfig.MAX_TOKENS
        self._top_p = LowTempModelConfig.TOP_P
        self._config_loaded = True

    # Create and cache the OpenAI client for fallback calls.
    def _get_client(self):
        self._load_config()

        if self._client is not None:
            return self._client

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is required only when Fuel Price Agent needs LLM fallback.")

        from openai import OpenAI

        self._client = OpenAI(api_key=api_key)
        return self._client

    # Expose the OpenAI Responses API to the extraction code.
    @property
    def responses(self):
        # Reuse one lazy OpenAI client for all fallback calls.
        return self._get_client().responses

    # Return the configured model name.
    @property
    def model_name(self) -> str:
        # Load config lazily and return the model id.
        self._load_config()
        return self._model_name

    # Return the configured model temperature.
    @property
    def temperature(self):
        # Read the fallback temperature from loaded config.
        self._load_config()
        return self._temperature

    # Return the configured maximum token count.
    @property
    def max_tokens(self):
        # Read max token count from loaded config.
        self._load_config()
        return self._max_tokens

    # Return the configured top-p value.
    @property
    def top_p(self):
        # Read top-p value from loaded config.
        self._load_config()
        return self._top_p


# Ensure the current interpreter uses the pinned dependency profile.
def validate_runtime_lock() -> None:
    mismatches: list[str] = []
    missing: list[str] = []
    locked_versions = locked_versions_for_current_runtime()

    for package_name, expected_version in locked_versions.items():
        try:
            installed_version = metadata.version(package_name)
        except metadata.PackageNotFoundError:
            installed_version = ""

        if not installed_version:
            missing.append(f"{package_name}=={expected_version}")
            continue

        if installed_version != expected_version:
            mismatches.append(f"{package_name}=={installed_version} (expected {expected_version})")

    if not missing and not mismatches:
        return

    details: list[str] = []
    if missing:
        details.append("missing: " + ", ".join(missing))
    if mismatches:
        details.append("version mismatch: " + ", ".join(mismatches))

    raise RuntimeError(
        "Fuel Price Agent runtime lock check failed: "
        + " | ".join(details)
        + ". Install pinned packages with: "
        + "`python -m pip install -r requirements.txt`"
    )


# Build runtime models while keeping OpenAI used only as fallback.
def build_models() -> dict[str, OpenAIFallbackModel]:
    return {"extractor": OpenAIFallbackModel()}


# Create the trusted source provider.
def build_provider() -> JsonTrustedFuelPriceSourceProvider:
    return JsonTrustedFuelPriceSourceProvider()


# Create the runtime page fetcher.
def build_page_fetcher() -> RuntimeTrustedFuelPricePageFetcher:
    return RuntimeTrustedFuelPricePageFetcher()


# Validate the request and convert it to a JSON-safe dict.
def normalize_request_payload(request: FuelPriceAgentRequest | Mapping[str, Any]) -> dict[str, Any]:
    if isinstance(request, FuelPriceAgentRequest):
        return request.model_dump(mode="json")

    return FuelPriceAgentRequest.model_validate(request).model_dump(mode="json")


# Build the CLI argument parser for request input.
def build_runner_argument_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    request_group = parser.add_mutually_exclusive_group(required=True)
    request_group.add_argument(
        "--request-json",
        help="One JSON payload that follows the Fuel Price Agent JSON request contract.",
    )
    request_group.add_argument(
        "--request-file",
        help="Path to a JSON file that follows the Fuel Price Agent JSON request contract.",
    )
    request_group.add_argument(
        "--request-stdin",
        action="store_true",
        help="Read the Fuel Price Agent JSON request payload from standard input.",
    )
    return parser


# Load and validate the request from CLI arguments.
def load_request_from_cli_args(args: argparse.Namespace) -> dict[str, Any]:
    if args.request_json:
        payload_text = args.request_json
    elif args.request_file:
        payload_text = Path(args.request_file).read_text(encoding="utf-8")
    else:
        payload_text = sys.stdin.read()

    if not payload_text.strip():
        raise ValueError("The Fuel Price Agent runner expected a non-empty JSON request payload.")

    return normalize_request_payload(json.loads(payload_text))
