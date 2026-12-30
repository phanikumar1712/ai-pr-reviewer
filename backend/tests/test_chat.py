import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


class TestReviewChat(unittest.TestCase):
    @patch("app.api.routes.review_routes.review_chat", return_value="OK")
    def test_blank_questions_do_not_call_the_model(self, chat):
        client = TestClient(app)
        response = client.post("/review/chat", json={"message": " \n "})
        self.assertEqual(response.status_code, 422)
        chat.assert_not_awaited()
        response = client.post("/review/chat", json={"message": " Explain this "})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["response"], "OK")
