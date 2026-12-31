import unittest

from app.core.constants import SUPPORTED_CATEGORIES
from app.services.diff_parser_service import parse_diff_files
from evaluation.comparison import compare, gate
from evaluation.dataset import load_cases
from evaluation.metrics import evaluate

CASES = load_cases()
BUG, FIX = [c for c in CASES if c.id.startswith("session-log-")]


def answer(label):
    return dict(file=label.file, category=label.category, severity=label.severity,
                issue=" ".join(group[0] for group in label.terms),
                suggestion="Use the corrected variant", code_snippet=label.evidence)


def record(case, *issues, **metadata):
    return dict(case_id=case.id, issues=list(issues), **metadata)


class DatasetTests(unittest.TestCase):
    def test_family_members_stay_together(self):
        self.assertEqual(len(CASES), 56)
        for bug, fix in zip(CASES[::2], CASES[1::2], strict=True):
            self.assertEqual(bug.id.removesuffix("-bug") + "-fix", fix.id)
            self.assertEqual(bug.split, fix.split)
            self.assertTrue(bug.expected)
            self.assertFalse(fix.expected)
            paths = parse_diff_files(bug.diff)
            self.assertEqual(paths, parse_diff_files(fix.diff))
            self.assertEqual(set(paths), {label.file for label in bug.expected})
        for split in ("dev", "test"):
            group = [c for c in CASES if c.split == split]
            self.assertEqual({f.category for c in group for f in c.expected}, set(SUPPORTED_CATEGORIES))

    def test_every_label_can_be_matched_and_anchored(self):
        rows = [record(c, *map(answer, c.expected)) for c in reversed(CASES)]
        result = evaluate(CASES, rows)["overall"]
        self.assertEqual(result["tp"], 31)
        for key in ("macro_f1", "f1", "line_accuracy", "severity_accuracy", "clean_pass_rate"):
            self.assertEqual(result[key], 1, key)


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.issue = answer(BUG.expected[0])

    def test_duplicates_and_clean_false_alarms(self):
        rows = [record(BUG, self.issue, self.issue, elapsed_ms=100),
                record(FIX, self.issue, elapsed_ms=10)]
        result = evaluate([BUG, FIX], rows)
        stats = result["overall"]
        self.assertEqual(stats["tp"], 1)
        self.assertEqual(stats["fp"], 2)
        self.assertEqual(stats["f1"], .5)
        self.assertEqual(stats["clean_false_alarm_rate"], 1)
        self.assertEqual(stats["mean_ms"], 55)
        self.assertEqual(stats["p95_ms"], 100)
        self.assertEqual(len(gate(result, .51, .5)), 2)

    def test_severity_and_line_are_scored_separately(self):
        issue = dict(self.issue, severity="low", code_snippet=None)
        result = evaluate([BUG], [record(BUG, issue)])
        stats = result["overall"]
        self.assertEqual(stats["f1"], 1)
        self.assertEqual(stats["line_accuracy"], 0)
        self.assertEqual(stats["severity_accuracy"], 0)
        self.assertEqual(result["severity_matrix"]["HIGH"]["LOW"], 1)
        self.assertIsNone(stats["clean_false_alarm_rate"])
        self.assertTrue(gate(result, maximum_false_alarm=1))

    def test_wrong_location_category_or_description_is_a_miss_and_an_extra(self):
        for field, value in (("file", "other.py"), ("category", "QUALITY"), ("issue", "Reformat")):
            issue = {**self.issue, field: value}
            stats = evaluate([BUG], [record(BUG, issue)])["overall"]
            self.assertEqual((stats["fp"], stats["fn"], stats["high_priority_recall"]), (1, 1, 0))

    def test_failed_review_never_passes_as_clean(self):
        result = evaluate([FIX], [record(FIX, failed_agents=["quality"])])
        self.assertEqual(result["overall"]["clean_pass_rate"], 0)
        self.assertIsNone(result["overall"]["f1"])
        self.assertTrue(gate(result))

    def test_invalid_records_are_rejected(self):
        row = record(BUG)
        for rows in ([], [row, row], [record(FIX)], [record(BUG, {})],
                     [record(BUG, elapsed_ms=float("nan"))], [record(BUG, failed_agents="quality")]):
            with self.assertRaises(ValueError):
                evaluate([BUG], rows)

    def test_comparison_tracks_regressions_and_rejects_different_inputs(self):
        old = dict(evaluate([BUG], [record(BUG, self.issue)]), run={"name": "previous"})
        new = evaluate([BUG], [record(BUG)])
        new["comparison"] = compare(new, old)
        self.assertEqual(new["comparison"]["regressed"], [BUG.id])
        self.assertTrue(gate(new, maximum_f1_drop=.1))
        with self.assertRaises(ValueError):
            compare(evaluate([FIX], [record(FIX)]), old)
