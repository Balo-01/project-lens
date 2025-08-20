import unittest
from unittest.mock import MagicMock
from chat_ai.chat_service import run_chat, ChatRequest 

# Fake OpenAI client to avoid real API calls
class MockClient:
    class chat:
        class completions:
            @staticmethod
            def create(**kwargs):
                # This mimics the response shape of OpenAI
                class Response:
                    class Choice:
                        class Message:
                            content = "Mocked response"  # fake reply
                        message = Message()
                    choices = [Choice()]
                return Response()

class TestChatService(unittest.TestCase):
    def test_run_chat_success(self):
        mock_client = MockClient()
        req = ChatRequest(user_input="Hello")       

        # Call run_chat with mocks
        result = run_chat(
            mock_client,
            success_logger=MagicMock(),
            error_logger=MagicMock(),
            request=req
        )

        # Validate expected behavior
        self.assertIn("Mocked response", result["reply"])
        self.assertIsNone(result["error"])

if __name__ == "__main__":
    unittest.main()
