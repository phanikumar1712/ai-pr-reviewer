import unittest

from app.services.diff_parser_service import summarize_diff


class TestDiffParser(unittest.TestCase):
    def test_paths_follow_diff_order_and_use_rename_destination(self):
        diff = """diff --git a/old file.py b/z file.py
+diff --git a/example b/example
diff --git a/a.py b/a.py
diff --git a/a.py b/a.py"""
        self.assertEqual(summarize_diff(diff)["changed_files"], ["z file.py", "a.py"])

    def test_increment_and_decrement_lines_inside_hunks(self):
        summary = summarize_diff("--- a/a.js\n+++ b/a.js\n@@ -1 +1 @@\n---count\n+++count")
        self.assertEqual(summary["added_lines_count"], 1)
        self.assertEqual(summary["removed_lines_count"], 1)
