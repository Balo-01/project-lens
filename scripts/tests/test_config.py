import unittest
import os
from dotenv import load_dotenv
from chat_ai.config import load_api_key

class TestConfig(unittest.TestCase):
    def setUp(self):
        # Create a temporary .env file
        with open(".env", "w") as f:
            f.write("OPENAI_API_KEY=sk-testkey123456\n")
        load_dotenv(override=True)

    def tearDown(self):
        # Clean up after test
        if os.path.exists(".env"):
            os.remove(".env")

    def test_load_api_key(self):
        key = load_api_key()
        self.assertEqual(key, "sk-testkey123456")

if __name__ == "__main__":
    unittest.main()
