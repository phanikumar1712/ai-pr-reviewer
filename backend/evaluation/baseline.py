"""Small, intentionally incomplete reference detector. Only reads added lines."""
import re

from app.github.anchors import right_hunks

RULES = [
    (r"\b(?:logger|console)\.\w+\([^)]*(?:token|password|private_key)", "SECURITY", "HIGH",
     "Possible secret logged", "Remove sensitive fields from logs."),
    (r"\bverify\s*=\s*False\b", "SECURITY", "HIGH",
     "Certificate verification disabled", "Verify the server certificate."),
    (r"^\s*def .+\w+\s*=\s*(?:\[\]|\{\})", "QUALITY", "MEDIUM",
     "Mutable default argument", "Initialize the collection inside the function."),
    (r"\b(\w+)\[\1\.length\]", "QUALITY", "HIGH",
     "Array index is out of bounds", "Check the final valid index."),
    (r"sorted\(.+\)\[-1\]", "PERFORMANCE", "MEDIUM",
     "Sorting just to find the maximum", "Use a linear maximum operation."),
    (r"\blen\(.+\.all\(\)\)", "PERFORMANCE", "MEDIUM",
     "Counting all records in memory", "Count records in the database."),
    (r"^\s*assert\s+True\b", "TESTING", "MEDIUM",
     "Assertion always passes", "Check the expected result."),
    (r"\b(?:test|it)\.skip\(", "TESTING", "HIGH",
     "Skipped test", "Re-enable the test."),
    (r"\bglobalThis\.", "ARCHITECTURE", "LOW",
     "Hidden global dependency", "Pass dependencies explicitly."),
    (r"\breturn\s+.*\|\|\s*\d+", "QUALITY", "LOW",
     "A falsy value may be replaced by a fallback", "Check for missing values explicitly."),
]


def detect(diff):
    issues = []
    for path, hunks in right_hunks(diff).items():
        for hunk in hunks:
            for index in sorted(hunk.added):
                line = hunk.lines[index]
                for pattern, category, severity, issue, suggestion in RULES:
                    if re.search(pattern, line):
                        issues.append(dict(file=path, category=category, severity=severity,
                                           issue=issue, suggestion=suggestion, code_snippet=line))
    return issues
