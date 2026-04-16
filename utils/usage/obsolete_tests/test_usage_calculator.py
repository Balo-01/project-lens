import sys
from pathlib import Path
import unittest
from warnings import deprecated

PROJECT_ROOT = Path(__file__).resolve().parents[3]  # utils/usage/tests/... -> repo root
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))  # make utils imports work from any cwd


from utils.usage.usage_calculator import UsageCalculator
from utils.usage.usage_models import DEFAULT_TOTALS_TEMPLATE


@deprecated("This test class is for testing purposes only and may be removed in future versions.")
class TestUsageCalculator(unittest.TestCase):
    def setUp(self):
        self.calculator = UsageCalculator()

    def test_count_tokens_input_empty(self):
        self.assertEqual(self.calculator.count_tokens_input([]), 0)

    def test_count_tokens_input_basic(self):
        messages = [{"content": "Hello world!", "name": "user"}]
        tokens = self.calculator.count_tokens_input(messages)
        self.assertIsInstance(tokens, int)
        self.assertGreater(tokens, 0)

    def test_count_tokens_output_empty(self):
        self.assertEqual(self.calculator.count_tokens_output(''), 0)

    def test_count_tokens_output_basic(self):
        text = "Hello, how are you?"
        tokens = self.calculator.count_tokens_output(text)
        self.assertIsInstance(tokens, int)
        self.assertGreater(tokens, 0)

    def test_cost_per_input(self):
        self.assertEqual(self.calculator.cost_per_input(0), 0.0)
        self.assertAlmostEqual(self.calculator.cost_per_input(1000), self.calculator.cfg.INPUT_USD_PER_1K)

    def test_cost_per_output(self):
        self.assertEqual(self.calculator.cost_per_output(0), 0.0)
        self.assertAlmostEqual(self.calculator.cost_per_output(1000), self.calculator.cfg.OUTPUT_USD_PER_1K)

    def test_cost_per_interaction(self):
        prompt = [{"content": "Hi!", "name": "user"}]
        completion = "Hello!"
        # Patch count_tokens_input and count_tokens_output for controlled test
        orig_count_tokens_input = self.calculator.count_tokens_input
        orig_count_tokens_output = self.calculator.count_tokens_output
        self.calculator.count_tokens_input = lambda x: 10
        self.calculator.count_tokens_output = lambda x: 5
        result = self.calculator.cost_per_interaction(prompt, completion)
        self.assertIn("prompt_tokens", result)
        self.assertIn("completion_tokens", result)
        self.assertIn("total_cost_usd", result)
        self.assertEqual(result["prompt_tokens"], 10)
        self.assertEqual(result["completion_tokens"], 5)
        self.calculator.count_tokens_input = orig_count_tokens_input
        self.calculator.count_tokens_output = orig_count_tokens_output

    def test_cost_per_interaction_error(self):
        # Pass invalid prompt_text (should be a list, but give a string)
        result = self.calculator.cost_per_interaction("not_a_list", "completion")
        self.assertEqual(result, DEFAULT_TOTALS_TEMPLATE)



if __name__ == '__main__':
    unittest.main()
