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
