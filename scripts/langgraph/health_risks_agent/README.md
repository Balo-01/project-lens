# Health Risks Agent

## Overview

The `health_risks_agent` is responsible for collecting and normalizing
travel-health and public-health risk signals from trusted healthcare sources.

The agent is designed to support downstream:
- verification agents
- orchestration workflows
- travel risk scoring systems

It does not calculate a final travel risk score. Instead, it produces
structured healthcare-related signals with confidence, severity and source
evidence metadata.

---

## Main Capabilities

- Fetches trusted healthcare and travel-health sources
- Supports destination-specific CDC Travelers Health pages
- Extracts:
  - vaccination guidance
  - disease outbreak indicators
  - public health alerts
  - travel-health notices
- Generates normalized risk signals
- Provides:
  - severity
  - confidence
  - destination relevance
  - evidence snippets
  - source references
- Handles missing/incomplete data gracefully
- Supports downstream orchestration and scoring workflows

---

## Trusted Sources

Examples of supported sources:

- CDC Travelers Health
- CDC Travel Health Notices
- CDC Yellow Book
- ECDC
- International SOS

---

## Architecture

```text
provider.py
    -> source selection and country-specific source generation

page_fetcher.py
    -> source fetching and HTTP handling

page_text.py
    -> HTML/text cleanup and normalization

cdc_destination_parser.py
    -> destination-specific CDC parsing

deterministic_extraction.py
    -> rule-based extraction and signal generation

output_contract.py
    -> normalized response contract

response_formatter.py
    -> human-readable formatting

manual_test_health_agent_chat.py
    -> interactive manual testing utility
```

---

## Signal Structure

Each signal may contain:

- category
- severity
- confidence
- destination relevance
- source metadata
- evidence snippets
- matched keywords
- disease mentions

Example categories:
- vaccination
- disease_outbreak
- public_health_alert
- travel_health_notice

---

## Manual Testing

Run the interactive tester:

```bash
docker exec -it streamlit_app python scripts/langgraph/health_risks_agent/manual_test_health_agent_chat.py
```

Example questions:

```text
Ce vaccinuri sunt recomandate pentru Kenya?
Ce riscuri medicale sunt în Norvegia?
Ce boli sunt în Malaysia?
What health risks are there in Thailand?
```

---

## Notes

- The agent uses deterministic extraction and lightweight parsing logic.
- Results should be treated as travel-risk intelligence, not medical advice.
- Destination-specific CDC pages are prioritized when available.
- Some signals may represent general healthcare guidance rather than
  confirmed outbreaks.