from __future__ import annotations

import re
from typing import Optional

from scripts.langgraph.health_risks_agent.health_agent_runner import (
    call_health_risk_agent,
)
from scripts.langgraph.health_risks_agent.provider import normalize_location_name
from scripts.langgraph.health_risks_agent.response_formatter import (
    format_health_response_as_text,
)


QUESTION_PREFIXES = [
    "ce riscuri medicale sunt in",
    "ce riscuri medicale sunt în",
    "ce riscuri medicare sunt in",
    "ce riscuri medicare sunt în",
    "exista epidemii in",
    "există epidemii în",
    "am nevoie de vaccin pentru",
    "ce vaccinuri sunt recomandate pentru",
    "ce boli sunt in",
    "ce boli sunt în",
    "ce pericole medicale sunt in",
    "ce pericole medicale sunt în",
    "care sunt riscurile medicale in",
    "care sunt riscurile medicale în",
    "what health risks are there in",
    "are there any disease outbreaks in",
    "do i need vaccines for",
    "what vaccines are recommended for",
    "health risks in",
    "medical risks in",
]


COUNTRY_CODES = {
    "Brazil": "BRA",
    "Kenya": "KEN",
    "Malaysia": "MYS",
    "Japan": "JPN",
    "Norway": "NOR",
    "Romania": "ROU",
    "Germany": "DEU",
    "France": "FRA",
    "Thailand": "THA",
    "Uganda": "UGA",
    "Nigeria": "NGA",
    "India": "IND",
    "Spain": "ESP",
    "Italy": "ITA",
    "China": "CHN",
    "Mexico": "MEX",
    "United States": "USA",
    "United Kingdom": "GBR",
    "South Korea": "KOR",
    "Democratic Republic of the Congo": "COD",
}


def normalize_text(text: str) -> str:
    return (
        str(text or "")
        .strip()
        .replace("?", "")
        .replace(".", "")
        .replace("!", "")
    )


def extract_location_candidate(question: str) -> str:
    cleaned_question = normalize_text(question)
    lowered = cleaned_question.lower()

    for prefix in QUESTION_PREFIXES:
        if lowered.startswith(prefix):
            location = cleaned_question[len(prefix):].strip()
            if location:
                return location

    match = re.search(
        r"\b(?:in|în|pentru|to|for)\s+(.+)$",
        cleaned_question,
        re.IGNORECASE,
    )

    if match:
        location = match.group(1).strip()
        if location:
            return location

    return cleaned_question


def extract_location_from_question(
    question: str,
) -> tuple[str, Optional[str]]:
    raw_location = extract_location_candidate(question)
    normalized_location = normalize_location_name(raw_location)
    country_code = COUNTRY_CODES.get(normalized_location)

    return normalized_location, country_code


def ask_health_agent(question: str) -> tuple[str, Optional[str], str]:
    location, country_code = extract_location_from_question(question)

    response = call_health_risk_agent(
        arrival_location=location,
        country_code=country_code,
    )

    formatted_response = format_health_response_as_text(response)

    return location, country_code, formatted_response


def print_intro() -> None:
    print("=" * 72)
    print("Health Risks Agent - Manual Interactive Test")
    print("=" * 72)
    print("Type 'exit' or 'quit' to stop.\n")

    print("Example questions:")
    print("- Ce vaccinuri sunt recomandate pentru Brazilia?")
    print("- Ce riscuri medicale sunt în Norvegia?")
    print("- Ce boli sunt în Malaysia?")
    print("- Există riscuri de malarie în Uganda?")
    print("- What health risks are there in Thailand?")
    print("- Do I need vaccines for Kenya?\n")


if __name__ == "__main__":
    print_intro()

    while True:
        question = input("Question: ").strip()

        if not question:
            continue

        if question.lower() in {"exit", "quit"}:
            print("\nExiting Health Risks Agent test.")
            break

        print("\nRunning health risk analysis...\n")

        try:
            location, country_code, answer = ask_health_agent(question)

            print(f"Detected location: {location}")

            if country_code:
                print(f"Country code: {country_code}")

            print("\n=== ANSWER ===\n")
            print(answer)
            print("\n=== END ANSWER ===\n")

        except Exception as exc:
            print("\nERROR:")
            print(f"{type(exc).__name__}: {str(exc)}")
            print()