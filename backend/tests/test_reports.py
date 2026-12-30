import unittest

from app.models.issue import Issue
from app.visualizer.folder_tree import build_folder_tree
from app.visualizer.review_output import build_structured_review


def finding(**changes):
    fields = dict(file="src/a.py", category="QUALITY", severity="LOW", issue="Unused", suggestion="Remove")
    return Issue(**{**fields, **changes})


class TestReports(unittest.TestCase):
    def test_directory_with_file_named_problem(self):
        issues = [finding(file="src/problem"), finding()]
        report = build_structured_review("Review", issues, build_folder_tree(issues))
        self.assertIn("problem", report["folder_view"])
        self.assertIn("a.py", report["folder_view"])

    def test_exact_duplicates_do_not_inflate_counts(self):
        from app.services.issue_service import merge_issues

        first = finding()
        second = finding(code_snippet="other location")
        issues = merge_issues([], [first, finding(), second], [], [], [])
        self.assertEqual(issues, [first, second])
