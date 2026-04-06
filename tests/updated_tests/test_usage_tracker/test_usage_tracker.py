import pytest

from utils.usage import UsageTracker
from utils.usage.usage_models import DEFAULT_TOTALS_TEMPLATE


@pytest.fixture
def tracker():
    return UsageTracker()


@pytest.fixture
def sample_data():
    return {
        "user_id": "user1",
        "session_id": "session1",
        "messages": [
            {
                "role": "user",
                "content": "Hello"
            }
        ],
        "completion_text": "Hi there!"
    }


def test_add_usage_returns_expected_keys(tracker, sample_data):
    result = tracker.add_usage(
        sample_data["user_id"],
        sample_data["session_id"],
        sample_data["messages"],
        sample_data["completion_text"]
    )
    assert "last_interaction" in result
    assert "session_totals" in result
    assert "user_totals" in result


def test_get_session_interactions_returns_added_interaction(tracker, sample_data):
    tracker.add_usage(sample_data["user_id"], sample_data["session_id"], sample_data["messages"], sample_data["completion_text"])
    interaction = tracker.get_session_interactions(sample_data["user_id"], sample_data["session_id"])

    assert len(interaction) == 1
    assert interaction[0]["user_id"] == sample_data["user_id"]
    assert interaction[0]["session_id"] == sample_data["session_id"]

def test_get_session_interactions_returns_empty_interaction(tracker):
    interaction = tracker.get_session_interactions("something","special")

    assert len(interaction) == 0

def test_get_session_totals_returns_zero_interaction(tracker):
    totals = tracker.get_session_totals("something", "special")
    assert totals == DEFAULT_TOTALS_TEMPLATE

def test_get_session_totals_increments_after_multiple_add_usage_calls(tracker, sample_data):
    tracker.add_usage(
        sample_data["user_id"],
        sample_data["session_id"],
        sample_data["messages"],
        sample_data["completion_text"]
    )

    tracker.add_usage(
        sample_data["user_id"],
        sample_data["session_id"],
        sample_data["messages"],
        sample_data["completion_text"]
    )

    session_totals = tracker.get_session_totals(sample_data["user_id"], sample_data["session_id"])
    assert session_totals["interactions"] == 2

def test_get_user_totals_returns_zero_interaction(tracker):
    totals = tracker.get_user_totals("something")
    assert totals == DEFAULT_TOTALS_TEMPLATE

def test_get_user_totals_increments_after_multiple_add_usage_calls(tracker, sample_data):
    tracker.add_usage(
        sample_data["user_id"],
        sample_data["session_id"],
        sample_data["messages"],
        sample_data["completion_text"]
    )

    tracker.add_usage(
        sample_data["user_id"],
        sample_data["session_id"],
        sample_data["messages"],
        sample_data["completion_text"]
    )

    session_totals = tracker.get_user_totals(sample_data["user_id"])

    assert session_totals["interactions"] == 2




