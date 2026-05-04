# Fuel Price Agent

This module extracts kerosene fuel price evidence for one trip request (`departure` and `arrival`) using trusted web sources first, then a guarded OpenAI fallback only when needed.

## Entry Point

```python
from scripts.langgraph.fuel_price_agent.fuel_agent_runner import call_fuel_agent_with_request

output = call_fuel_agent_with_request(request=payload)
```

Manual smoke helper:

```bash
python tests/manual/manual_test_fuel_agent_print.py
```

## Input Contract

```json
{
  "policyRequestId": "string",
  "departureLocation": {
    "value": "string",
    "type": "city | airport | region | country",
    "countryCode": "string"
  },
  "arrivalLocation": {
    "value": "string",
    "type": "city | airport | region | country",
    "countryCode": "string"
  },
  "travelDates": {
    "startDate": "YYYY-MM-DD",
    "endDate": "YYYY-MM-DD"
  }
}
```

Validation highlights:

- Unknown fields are rejected.
- `countryCode` accepts `ISO alpha-2` and `ISO alpha-3`.
- Known ISO3 codes are normalized to ISO2 (`ROU -> RO`).
- Date range must satisfy `endDate >= startDate`.


## Output Contract

The root output contains:

- `agent`
- `policyRequestId`
- `travelDates`
- `fuelPriceEvidence` (always includes both roles: `departure`, `arrival`)
- `notFoundLocations`

Each `fuelPriceEvidence` item contains:

- `locationRole`
- `inputLocation`
- `fuelPriceData`
- `sourceReferences` (nested per location role)
  - each source reference includes: `sourceReferenceId`, `sourceName`, `sourceUrl`, `credibility`, `confidenceScore`
- `status`: `data_found | data_not_found`
- `extractionMethod`: `webscraping | openai | webscraping & openai`
- `retrievedAt`
- `reason` (null for `data_found`)



## Main Flow

1. Validate request (`schemas.py`).
2. Select trusted sources (`provider.py`) and sort by `confidenceScore` descending.
3. Fetch and prepare source page text (`page_fetcher.py`, `page_text.py`).
4. Try deterministic extraction (`deterministic_extraction.py`):
   - country table (`USD/Liter`)
   - chart rows
   - regional reference price rows
   - global reference price row
5. If deterministic parsing fails, try OpenAI fallback (`ai_fallback.py`) with strict guards:
   - `found=true`
   - `locationVerified=true`
   - resolvable lookup country
   - lookup country matches input country when input is resolvable
6. Build final output and `data_not_found` reasons (`output_contract.py`).

For regional reference rows, unit detection is read in source order. Example: `cts/gal` before `$/bbl` before `$/t`.

## File Guide

- `ai_fallback.py`: prompt, model call, safe JSON parsing, strict fallback acceptance rules.
- `country_reference.py`: static maps for country aliases, regions, and pricing-zone labels.
- `country_tools.py`: country code normalization helpers, alias/slug generation, resolvable-country checks, zone candidate logic.
- `deterministic_extraction.py`: deterministic regex extraction for country prices and reference prices.
- `fuel_agent_runner.py`: sync public runner entry point.
- `output_contract.py`: final contract builder, not-found evidence builder, reason messages.
- `page_fetcher.py`: safe runtime downloader, URL safety, HTML text extraction, chart/OCR augmentation, fetch URL builder.
- `page_text.py`: keyword-window relevance extraction and compact source text preparation.
- `pipeline.py`: end-to-end orchestration over sources and location roles.
- `provider.py`: trusted source catalog loader and filter logic.
- `runtime.py`: runtime factories (`models`, `provider`, `fetcher`) and CLI request loading.
- `schemas.py`: Pydantic request/output/source/page models and validators.
- `data/fuel_price_sources/trusted_fuel_price_sources.json`: trusted source catalog used by provider.

## Tests

- `tests/updated_tests/test_fuel_price_agent/test_fuel_agent.py`: full unit and flow coverage (request validation, source filtering, deterministic parsing, fallback guards, output contract, runtime utilities).
- `tests/manual/manual_test_fuel_agent_print.py`: manual smoke script with many real-world request examples; prints input/output for visual inspection.

## Useful Commands

Run full fuel-agent test suite:

```bash
python -m pytest tests/updated_tests/test_fuel_price_agent/test_fuel_agent.py -q
```

Run manual print smoke script:

```bash
python tests/manual/manual_test_fuel_agent_print.py
```

Install the locked dependency profile used to keep web-scraping behavior consistent across machines:

```bash
python -m pip install -r requirements.txt
```

Check runtime parity on another machine:

```bash
python -m scripts.langgraph.fuel_price_agent.check_runtime_environment
```

Bootstrap runtime prerequisites and then validate parity (Windows/macOS):

```bash
python -m scripts.langgraph.fuel_price_agent.check_runtime_environment --build
```

The check exits with code `1` if package versions differ from the locked profile.
It also runs a small OCR runtime health check and exits with code `1` when OCR initialization fails.
With `--build`, the command also runs `pip install -r requirements-runtime.txt` in the current interpreter environment.
For native OCR prerequisites, `--build` auto-selects the installer for the current host:

- Windows: `https://aka.ms/vs/17/release/vc_redist.x64.exe`
- macOS: `https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh` then `https://formulae.brew.sh/formula/libomp`

If the native installer step cannot complete (for example because elevation is blocked on Windows), the JSON report includes details in `nativeRuntime.details.error`.

Note: the print smoke script performs live web fetching and may take time depending on network speed and remote source response.
