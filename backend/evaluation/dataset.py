"""Expand paired fixtures into reproducible PR diffs and private answer keys."""
import hashlib
import json
import re
from dataclasses import asdict, dataclass
from difflib import unified_diff
from pathlib import Path

from app.core.constants import MAX_DIFF_LENGTH, SUPPORTED_CATEGORIES, SUPPORTED_SEVERITIES

GOLDEN = Path(__file__).with_name("golden")
VERSION = "1.0"


@dataclass(frozen=True)
class Finding:
    file: str
    category: str
    severity: str
    line: int
    evidence: str
    reason: str
    terms: list[list[str]]


@dataclass(frozen=True)
class Case:
    id: str
    split: str
    language: str
    diff: str
    expected: list[Finding]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def patch(path, before, after):
    lines = unified_diff(before.splitlines(), after.splitlines(), "a/" + path, "b/" + path, lineterm="")
    return f"diff --git a/{path} b/{path}\n" + "\n".join(lines) + "\n"


def expand(row):
    family = row["id"]
    require(re.fullmatch("[a-z0-9-]+", family), "Invalid family ID")
    require(row["split"] in ("dev", "test"), "Invalid split")
    require(row["language"] in ("python", "javascript"), "Unknown language")
    require(row["files"], "No files")
    paths = set()
    for change in row["files"]:
        path = change["path"]
        require(re.fullmatch(r"[\w./-]+", path) and not path.startswith("/") and ".." not in path, "Invalid path")
        require(path not in paths, "Duplicate path")
        paths.add(path)
        variants = [change[name] for name in ("before", "bug", "fix")]
        require(all(isinstance(code, str) for code in variants), "Expected source text")
        require(len({tuple(code.splitlines()) for code in variants}) == 3, "Identical variants")
        require(change["findings"], "Missing findings")
    for variant in ("bug", "fix"):
        diff = ""
        expected = []
        for change in row["files"]:
            path = change["path"]
            after = change[variant]
            diff += patch(path, change["before"], after)
            if variant == "fix":
                continue
            for label in change["findings"]:
                evidence = label["evidence"]
                require(evidence.strip() and after.splitlines().count(evidence) == 1, "Ambiguous evidence")
                require(evidence not in change["before"].splitlines(), "Evidence must be new")
                require(evidence not in change["fix"].splitlines(), "Fix retains original evidence")
                require(label["category"] in SUPPORTED_CATEGORIES, "Invalid category")
                require(label["severity"] in SUPPORTED_SEVERITIES, "Invalid severity")
                require(label["reason"].strip(), "Missing rationale")
                require(label["terms"] and all(isinstance(group, list) and group and
                        all(isinstance(t, str) and t.strip() for t in group)
                        for group in label["terms"]), "Invalid term groups")
                finding = Finding(file=path, line=after.splitlines().index(evidence) + 1, **label)
                require(finding not in expected, "Duplicate label")
                expected.append(finding)
        require(len(diff) <= MAX_DIFF_LENGTH, "Diff would be truncated")
        yield Case(f"{family}-{variant}", row["split"], row["language"], diff, expected)


def load_cases(root=GOLDEN):
    cases = []
    seen = set()
    for source in sorted(root.glob("*.json")):
        rows = json.loads(source.read_text(encoding="utf-8"))
        require(isinstance(rows, list) and rows, f"{source.name}: expected a nonempty array")
        for row in rows:
            require(isinstance(row, dict), f"{source.name}: expected a family object")
            try:
                for case in expand(row):
                    require(case.id not in seen, "Duplicate case ID")
                    seen.add(case.id)
                    cases.append(case)
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                raise ValueError(f"{source.name} / {row.get('id')}: {exc}") from exc
    require(cases, "Empty dataset")
    require(len({case.diff for case in cases}) == len(cases), "Repeated diffs")
    return cases


def fingerprint(cases):
    data = json.dumps([asdict(c) for c in cases], sort_keys=True)
    return hashlib.sha256(data.encode()).hexdigest()
