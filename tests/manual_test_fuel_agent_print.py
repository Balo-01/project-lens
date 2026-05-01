import json
import sys
from pathlib import Path

# Keep imports valid from the real project and from the delivered zip.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.langgraph.fuel_price_agent.fuel_agent_runner import call_fuel_agent_with_request

# These requests cover normal, ISO3, rare, mixed, and no-data paths.
TEST_REQUESTS = [
    {"policyRequestId": "PR-019", "departureLocation": {"value": "Sydney", "type": "city", "countryCode": "AU"}, "arrivalLocation": {"value": "New York", "type": "city", "countryCode": "US"}, "travelDates": {"startDate": "2027-12-01", "endDate": "2027-12-15"}},
    {"policyRequestId": "PR-020", "departureLocation": {"value": "Johannesburg", "type": "city", "countryCode": "ZA"}, "arrivalLocation": {"value": "Beijing", "type": "city", "countryCode": "CN"}, "travelDates": {"startDate": "2028-01-01", "endDate": "2028-01-10"}},
    {"policyRequestId": "PR-ISO3-002", "departureLocation": {"value": "Tokyo", "type": "city", "countryCode": "JPN"}, "arrivalLocation": {"value": "Amman", "type": "city", "countryCode": "JOR"}, "travelDates": {"startDate": "2026-07-01", "endDate": "2026-07-08"}},
    {"policyRequestId": "PR-ISO3-003", "departureLocation": {"value": "JFK", "type": "airport", "countryCode": "USA"}, "arrivalLocation": {"value": "Toronto", "type": "city", "countryCode": "CAN"}, "travelDates": {"startDate": "2027-02-12", "endDate": "2027-02-18"}},
    {"policyRequestId": "PR-REGION-001", "departureLocation": {"value": "Europe", "type": "region", "countryCode": "FRA"}, "arrivalLocation": {"value": "Middle East", "type": "region", "countryCode": "JOR"}, "travelDates": {"startDate": "2027-03-01", "endDate": "2027-03-08"}},
    {"policyRequestId": "PR-REGION-002", "departureLocation": {"value": "Central Asia", "type": "region", "countryCode": "KAZ"}, "arrivalLocation": {"value": "Caucasus", "type": "region", "countryCode": "GEO"}, "travelDates": {"startDate": "2027-04-01", "endDate": "2027-04-08"}},
    {"policyRequestId": "PR-RARE-002", "departureLocation": {"value": "Greenland", "type": "country", "countryCode": "GRL"}, "arrivalLocation": {"value": "Iceland", "type": "country", "countryCode": "ISL"}, "travelDates": {"startDate": "2027-03-11", "endDate": "2027-03-18"}},
    {"policyRequestId": "PR-RARE-003", "departureLocation": {"value": "Micronesian Islands", "type": "region", "countryCode": "FSM"}, "arrivalLocation": {"value": "Marshall Islands", "type": "country", "countryCode": "MHL"}, "travelDates": {"startDate": "2027-02-10", "endDate": "2027-02-17"}},
    {"policyRequestId": "PR-OPENAI-TEST", "departureLocation": {"value": "Fakeville", "type": "city", "countryCode": "XX"}, "arrivalLocation": {"value": "Nowhereland", "type": "city", "countryCode": "YY"}, "travelDates": {"startDate": "2028-04-01", "endDate": "2028-04-10"}},
    {"policyRequestId": "PR-OPENAI-NOMAP", "departureLocation": {"value": "Unmapped City", "type": "city", "countryCode": "ZZZ"}, "arrivalLocation": {"value": "Unmapped Land", "type": "city", "countryCode": "YYY"}, "travelDates": {"startDate": "2029-01-01", "endDate": "2029-01-10"}},
]


# Run all requests and print input, output, and source details.
def run_all() -> None:
    for request in TEST_REQUESTS:
        print("\n\n=== INPUT ===========================================================================\n", json.dumps(request, indent=2))
        output = call_fuel_agent_with_request(request=request)
        print("\n\n=== OUTPUT ==============================================================================\n", json.dumps(output, indent=2))


# Run the batch script when the file is executed directly.
if __name__ == "__main__":
    run_all()
