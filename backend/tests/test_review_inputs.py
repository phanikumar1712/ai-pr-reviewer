import unittest

from app.github.fetch_pr import parse_pr_url


class TestReviewInputs(unittest.TestCase):
    def test_links_copied_from_pr_tabs(self):
        base = "https://github.com/team-1/my.repo/pull/42"
        for suffix in ("/files#diff-123", "/commits/", "/checks?check_run_id=7", "?w=1"):
            with self.subTest(suffix=suffix):
                self.assertEqual(parse_pr_url(base + suffix), parse_pr_url(base))

    def test_invalid_repository_or_number(self):
        for path in ("a/b/pull/0", "a/../pull/1", "a/b/pull/1abc", "a/b/pull/1/extra"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                parse_pr_url("https://github.com/" + path)
