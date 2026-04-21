import sys
from pathlib import Path
import unittest
from warnings import deprecated

PROJECT_ROOT = Path(__file__).resolve().parents[3]  # utils/usage/tests/... -> repo root
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))  # make utils imports work from any cwd


from utils.usage.usage_tracker import UsageTracker

@deprecated("This file will be removed in future version")
class TestUsageTracker(unittest.TestCase):
    def setUp(self):
        self.tracker = UsageTracker()
        self.user_id = "user1"
        self.session_id = "session1"
        self.messages = [{"role": "user", "content": "Hello!"}]
        self.completion_text = "Hi there!"

    def test_add_usage_and_get_session_interactions(self):
        result = self.tracker.add_usage(
            self.user_id,
            self.session_id,
            self.messages,
            self.completion_text,
        )
        self.assertIn("last_interaction", result)
        self.assertIn("session_totals", result)
        self.assertIn("user_totals", result)
        interactions = self.tracker.get_session_interactions(
            self.user_id,
            self.session_id
        )
        self.assertEqual(len(interactions), 1)
        self.assertEqual(interactions[0]["user_id"], self.user_id)
        self.assertEqual(interactions[0]["session_id"], self.session_id)

    def test_get_session_totals_empty(self):
        totals = self.tracker.get_session_totals("nouser", "nosession")
        self.assertIn("interactions", totals)
        self.assertEqual(totals["interactions"], 0)

    def test_get_user_totals_empty(self):
        totals = self.tracker.get_user_totals("nouser")
        self.assertIn("interactions", totals)
        self.assertEqual(totals["interactions"], 0)

    def test_session_and_user_totals_increment(self):
        self.tracker.add_usage(
            self.user_id,
            self.session_id,
            self.messages,
            self.completion_text
        )
        self.tracker.add_usage(
            self.user_id,
            self.session_id,
            self.messages,
            self.completion_text
        )
        session_totals = self.tracker.get_session_totals(
            self.user_id,
            self.session_id
        )
        user_totals = self.tracker.get_user_totals(self.user_id)
        self.assertEqual(session_totals["interactions"], 2)
        self.assertEqual(user_totals["interactions"], 2)


if __name__ == "__main__":
    unittest.main()
