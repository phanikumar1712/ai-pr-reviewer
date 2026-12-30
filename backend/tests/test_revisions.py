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

    @patch("app.github.revisions.requests.get")
    async def test_compare_uses_only_descendant_revisions(self, get):
        from unittest.mock import Mock
        from app.github.revisions import compare_diff, UnchangedRevision

        url = "https://github.com/a/b/pull/1"
        a, b = "a" * 40, "b" * 40
        with self.assertRaises(UnchangedRevision):
            compare_diff(url, "token", a, a)
        get.assert_not_called()
        info = Mock(status_code=200)
        info.json.return_value = {"status": "diverged"}
        get.return_value = info
        self.assertIsNone(compare_diff(url, "token", a, b))
        info.json.return_value = {"status": "ahead"}
        get.side_effect = [info, Mock(text="new diff")]
        self.assertEqual(compare_diff(url, "token", a, b), "new diff")
        self.assertTrue(get.call_args.args[0].endswith(f"/compare/{a}...{b}"))
