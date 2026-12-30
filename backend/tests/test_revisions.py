import unittest
from unittest.mock import patch

from app.services.review_context import ReviewContext
from app.services.review_service import load_diff


class TestRevisions(unittest.IsolatedAsyncioTestCase):
    @patch("app.services.review_service.read_head", side_effect=["a" * 40, "b" * 40])
    @patch("app.services.review_service.fetch_pr_diff", return_value="diff")
    async def test_moving_pr_does_not_produce_a_mislabeled_review(self, fetch, head):
        with self.assertRaisesRegex(ValueError, "changed"):
            await load_diff("url", "fixture", ReviewContext(1))

    @patch("app.services.review_service.read_head", return_value="a" * 40)
    @patch("app.services.review_service.fetch_pr_diff")
    async def test_superseded_delivery_skips_download(self, fetch, head):
        with self.assertRaisesRegex(ValueError, "superseded"):
            await load_diff("url", "fixture", ReviewContext(1, head_sha="b" * 40))
        fetch.assert_not_called()
