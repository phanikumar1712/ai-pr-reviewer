import asyncio
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from evaluation.__main__ import main
from evaluation.baseline import detect
from evaluation.dataset import load_cases
from evaluation.runner import review_one


class RunnerTests(unittest.IsolatedAsyncioTestCase):
    async def test_timeout_and_error_preserve_successful_findings(self):
        case = next(c for c in load_cases() if c.id == "session-log-bug")
        states = []

        async def security(state):
            states.append(state)
            return {"security_issues": [SimpleNamespace(model_dump=lambda: detect(case.diff)[0])]}

        async def slow(state):
            await asyncio.sleep(10)

        async def broken(state):
            raise RuntimeError("provider error")

        agents = {"security": security, "testing": slow, "quality": broken}
        row = await review_one(case.diff, "sample-model", .05, agents)
        self.assertEqual(row["failed_agents"], ["testing", "quality"])
        self.assertEqual(len(row["issues"]), 1)
        self.assertEqual(states[0]["diff"], case.diff)
        self.assertEqual(states[0]["preferences"]["models"]["security"], "sample-model")
        self.assertNotIn(case.id, repr(states))
        self.assertNotIn(case.expected[0].reason, repr(states))


class CommandTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.enterContext(redirect_stdout(StringIO()))

    def test_replay_matches_baseline_and_refuses_overwrite(self):
        first = self.root / "first"
        self.assertEqual(main(["baseline", "--out", str(first)]), 0)
        with self.assertRaisesRegex(ValueError, "not empty"):
            main(["baseline", "--out", str(first)])
        second = self.root / "second"
        self.assertEqual(main(["score", "--predictions", str(first / "predictions.jsonl"),
                               "--compare", str(first / "report.json"), "--max-f1-drop", "0",
                               "--out", str(second)]), 0)
        report = json.loads((second / "report.json").read_text())
        self.assertEqual(report["comparison"]["delta"]["f1"], 0)
        self.assertEqual(report["comparison"]["regressed"], [])
        self.assertIn("Micro F1", (second / "summary.md").read_text())

    def test_gate_failure_still_writes_escaped_evidence(self):
        data = self.root / "sample.jsonl"
        case = "session-log-fix"
        issue = dict(file="session.py", category="quality", severity="low",
                     issue="<script>alert(1)</script>", suggestion="Remove")
        data.write_text(json.dumps(dict(case_id=case, issues=[issue])))
        out = self.root / "result"
        code = main(["score", "--case", case, "--predictions", str(data),
                     "--max-false-alarm", "0", "--out", str(out)])
        self.assertEqual(code, 1)
        html = (out / "report.html").read_text()
        self.assertNotIn(issue["issue"], html)
        self.assertIn("&lt;script&gt;", html)
