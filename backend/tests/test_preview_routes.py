import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


class TestReviewRoutes(unittest.TestCase):
    client = TestClient(app)
    url = "https://github.com/acme/project/pull/7"

    def test_bad_urls_return_validation_errors_before_review(self):
        payload = {"pr_url": "not a pull request"}
        self.assertEqual(self.client.post("/review", json=payload).status_code, 422)
        self.assertEqual(self.client.get("/review/stream", params=payload).status_code, 422)

    @patch("app.api.routes.review_routes.stream_pr_review")
    def test_stream_forwards_preview_flag(self, stream):
        async def events():
            yield {"event": "complete", "data": "{}"}

        stream.return_value = events()
        response = self.client.get("/review/stream", params={
            "pr_url": self.url, "post_to_github": "false",
        })
        self.assertIn("event: complete", response.text)
        stream.assert_called_once_with(self.url, post_to_github=False, token=None)

    @patch("app.api.routes.review_routes.run_pr_review")
    def test_post_preview_and_legacy_default(self, review):
        review.return_value = {
            "summary": "OK", "issues": [], "files_with_issues": [],
            "folder_view": "", "folder_tree": {},
            "stats": {"total_issues": 0, "files_affected": 0, "by_severity": {}, "by_category": {}},
        }
        for extra, expected in [({"post_to_github": False}, False), ({}, True)]:
            response = self.client.post("/review", json={"pr_url": self.url, **extra})
            self.assertEqual(response.status_code, 200)
            review.assert_awaited_with(self.url, post_to_github=expected, token=None)

    def test_incremental_requests_need_an_account(self):
        params = {"pr_url": self.url, "incremental": True}
        self.assertEqual(self.client.get("/review/stream", params=params).status_code, 401)
        self.assertEqual(self.client.post("/review", json=params).status_code, 401)
