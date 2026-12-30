import subprocess
import tempfile
import unittest
from pathlib import Path

from app.github.anchors import Hunk
from app.github.patches import build_patch


class TestPatches(unittest.TestCase):
    def test_apply_to_checked_out_head(self):
        lines = ["one", "two", "three", "bug()", "five", "six", "seven"]
        hunk = Hunk(1, lines, {3})
        patch = build_patch("demo.py", hunk, 3, "bug()", "fix()\nverify()")
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, "demo.py")
            source.write_text("\n".join(lines) + "\n")
            subprocess.run(["git", "apply", "-"], cwd=folder, input=patch, text=True, check=True)
            self.assertEqual(source.read_text().splitlines(), lines[:3] + ["fix()", "verify()"] + lines[4:])

    def test_rejects_unsafe_paths_empty_suggestions_and_unmodified_code(self):
        hunk = Hunk(1, ["a"], {0})
        for path, suggestion in [("../out", "b"), (".git/config", "b"), ("/tmp/x", "b"),
                                 ("a.py", ""), ("a.py", "a"), ("a.py", "```py\nb\n```")]:
            self.assertIsNone(build_patch(path, hunk, 0, "a", suggestion))
