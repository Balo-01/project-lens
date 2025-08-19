# tests/test_chat_service.py
import unittest
from unittest.mock import MagicMock
from chat_ai.chat_service import run_chat, ChatRequest 

class MockClient:
    class chat:
        class completions:
            @staticmethod
            def create(**kwargs):
                class Response:
                    class Choice:
                        class Message:
                            content = "Mocked response"
                        message = Message()
                    choices = [Choice()]
                return Response()

class TestChatService(unittest.TestCase):
    def test_run_chat_success(self):
        mock_client = MockClient()
        req = ChatRequest(user_input="Hello")       
        result = run_chat(
            mock_client,
            success_logger=MagicMock(),
            error_logger=MagicMock(),
            request=req                              
        )
        self.assertIn("Mocked response", result["reply"])
        self.assertIsNone(result["error"])

if __name__ == "__main__":
    unittest.main()
