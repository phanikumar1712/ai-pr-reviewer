"""Match source snippets only to unique, contiguous right-side diff lines."""
from collections import defaultdict
from dataclasses import dataclass, field
import re

from app.github.patches import build_patch


@dataclass
class Hunk:
    start: int
    lines: list[str] = field(default_factory=list)
    added: set[int] = field(default_factory=set)
    no_newline: bool = False


def right_hunks(diff):
    files = defaultdict(list)
    path = hunk = None
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            path = hunk = None
        elif hunk is None and line.startswith("+++ b/"):
            path = line[6:].removesuffix("\t")
        elif line.startswith("@@ "):
            match = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
            hunk = None
            if path and match:
                hunk = Hunk(int(match[1]))
                files[path].append(hunk)
        elif hunk and line.startswith((" ", "+")):
            if line.startswith("+"):
                hunk.added.add(len(hunk.lines))
            hunk.lines.append(line[1:])
        elif hunk and line.startswith("\\ No newline"):
            hunk.no_newline = True
    return files


def locate(hunks, snippet):
    if not snippet or not snippet.strip():
        return None
    target = snippet.splitlines()
    result = None
    for hunk in hunks:
        for i, line in enumerate(hunk.lines):
            if line != target[0] or hunk.lines[i:i + len(target)] != target:
                continue
            if result is not None:
                return None
            added = next((j for j in range(i, i + len(target)) if j in hunk.added), None)
            result = (hunk, i, added)
    return result if result and result[2] is not None else None


def annotate(report, diff):
    files = right_hunks(diff)
    for file in report.files_with_issues:
        for issue in file.issues:
            match = locate(files.get(file.path, []), issue.code_snippet)
            if match:
                hunk, start, added = match
                issue.line = hunk.start + added
                issue.patch = build_patch(file.path, hunk, start, issue.code_snippet, issue.suggestion_snippet)


def inline_comments(report):
    return [
        {"path": file.path, "line": issue.line, "side": "RIGHT",
         "body": f"**{issue.severity} · {issue.category}**\n\n{issue.problem}\n\n{issue.recommendation}"}
        for file in report.files_with_issues for issue in file.issues if issue.line
    ][:30]
