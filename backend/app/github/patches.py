"""Create reviewable unified patches from exact AI snippet replacements."""
from pathlib import PurePosixPath
import re


def build_patch(path, hunk, start, original, replacement):
    if (not replacement or not replacement.strip() or hunk.no_newline
            or replacement.lstrip().startswith("```") or "\x00" in replacement):
        return None
    parts = PurePosixPath(path).parts
    if (not parts or path.startswith("/") or any(p.lower() in {"..", ".git"} for p in parts)
            or not re.fullmatch(r"[\w./ -]+", path)):
        return None
    old, new = original.splitlines(), replacement.splitlines()
    if old == new:
        return None
    before = hunk.lines[max(0, start - 3):start]
    end = start + len(old)
    after = hunk.lines[end:end + 3]
    line = hunk.start + start - len(before)
    context = len(before) + len(after)
    result = [
        f"diff --git a/{path} b/{path}",
        f"--- a/{path}", f"+++ b/{path}",
        f"@@ -{line},{len(old) + context} +{line},{len(new) + context} @@",
        *(" " + text for text in before),
        *("-" + text for text in old),
        *("+" + text for text in new),
        *(" " + text for text in after),
    ]
    return "\n".join(result) + "\n"
