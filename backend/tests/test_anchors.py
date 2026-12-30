import unittest

from app.github.anchors import locate, right_hunks

DIFF = """diff --git a/demo.py b/demo.py
--- a/demo.py
+++ b/demo.py
@@ -4,3 +4,3 @@
 before
-old
+bug()
 after
@@ -30 +30 @@
-old
+last()
"""


class TestAnchors(unittest.TestCase):
    def test_locates_first_changed_line_in_a_multiline_snippet(self):
        hunks = right_hunks(DIFF)["demo.py"]
        hunk, _, added = locate(hunks, "before\nbug()")
        self.assertEqual(hunk.start + added, 5)
        self.assertEqual(locate(hunks, "last()")[0].start, 30)

    def test_ambiguous_deleted_or_context_only_lines_are_skipped(self):
        hunks = right_hunks(DIFF)["demo.py"]
        for text in ("before", "old", "missing", "after\nlast()", ""):
            self.assertIsNone(locate(hunks, text))
        self.assertIsNone(locate(hunks * 2, "bug()"))


class TestInlineReview(unittest.IsolatedAsyncioTestCase):
    async def test_submit_uses_one_review_pinned_to_the_analyzed_head(self):
        from unittest.mock import patch
        from app.github.anchors import annotate
        from app.models.issue import Issue
        from app.models.response_models import ReviewResponse
        from app.services.review_context import ReviewContext
        from app.services.review_service import submit
        from app.visualizer.review_output import build_structured_review

        issue = Issue(file="demo.py", severity="HIGH", category="QUALITY", issue="bug",
                      suggestion="fix", code_snippet="bug()")
        report = ReviewResponse(**build_structured_review("summary", [issue], {}))
        annotate(report, DIFF)
        url = "https://github.com/org/demo/pull/7"
        context = ReviewContext(1, head_sha="a" * 40)
        with patch("app.services.review_service.read_head", return_value=context.head_sha), \
             patch("app.github.review_pr.github_post") as post:
            await submit(url, "fixture", context, report)
        post.assert_called_once()
        payload = post.call_args.args[1]
        self.assertEqual(payload["comments"][0]["line"], 5)
        self.assertEqual(payload["commit_id"], context.head_sha)
        self.assertEqual(payload["event"], "REQUEST_CHANGES")
        self.assertTrue(report.submitted)
