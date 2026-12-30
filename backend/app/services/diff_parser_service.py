import re


def parse_diff_files(diff: str) -> list[str]:
    pattern = r"^diff --git a/.*? b/([^\r\n]+)"
    matches = re.findall(pattern, diff, re.MULTILINE)
    return list(dict.fromkeys(matches))


def _changed_lines(diff: str, prefix: str) -> list[str]:
    lines = []
    in_hunk = False
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            in_hunk = False
        elif line.startswith("@@ "):
            in_hunk = True
        elif line.startswith(prefix) and (in_hunk or not line.startswith(prefix * 3)):
            lines.append(line)
    return lines


def extract_added_lines(diff: str) -> list[str]:
    return _changed_lines(diff, "+")


def extract_removed_lines(diff: str) -> list[str]:
    return _changed_lines(diff, "-")


def summarize_diff(diff: str) -> dict:
    return {
        "changed_files": parse_diff_files(diff),
        "added_lines_count": len(extract_added_lines(diff)),
        "removed_lines_count": len(extract_removed_lines(diff)),
    }
