import unittest

from app.models.issue import Issue
from app.models.response_models import ReviewResponse
from app.services.risk import assess_risk
from app.visualizer.review_output import build_structured_review


def report(*levels, **flags):
    issues = [Issue(file="x.py", issue=str(i), category="QUALITY", suggestion="fix", severity=level)
              for i, level in enumerate(levels)]
    return ReviewResponse(**build_structured_review("summary", issues, {}), **flags)


class TestRisk(unittest.TestCase):
    def test_severity_overrides_volume(self):
        risk = assess_risk(report(" High ", "medium", "low"))
        self.assertEqual(risk.level, "high")
        self.assertEqual(len(risk.reasons), 2)
        self.assertEqual(assess_risk(report("WARNING")).level, "moderate")

    def test_volume_threshold_and_clean_reports(self):
        self.assertEqual(assess_risk(report()).level, "low")
        self.assertEqual(assess_risk(report(*["LOW"] * 4)).level, "low")
        self.assertEqual(assess_risk(report(*["LOW"] * 5)).level, "moderate")

    def test_missing_coverage_is_not_low_risk(self):
        for data in (report("unknown"), report(failed_agents=["testing"]),
                     report(truncated=True), report(baseline_sha="a" * 40)):
            risk = assess_risk(data)
            self.assertEqual(risk.level, "unrated")
            self.assertTrue(risk.reasons)
