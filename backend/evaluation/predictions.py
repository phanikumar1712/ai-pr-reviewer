"""Validate cached runs before scoring so missing results never look clean."""
import json
import math

from app.core.constants import SUPPORTED_CATEGORIES, SUPPORTED_SEVERITIES
from evaluation.dataset import require


def normalize(issue):
    require(isinstance(issue, dict), "Each issue must be an object")
    result = {}
    for key in ("file", "category", "severity", "issue", "suggestion"):
        value = issue.get(key)
        require(isinstance(value, str) and value.strip(), f"Invalid {key}")
        result[key] = value.strip()
    for field, allowed in (("category", SUPPORTED_CATEGORIES), ("severity", SUPPORTED_SEVERITIES)):
        result[field] = result[field].upper()
        require(result[field] in allowed, f"Unknown {field}: {result[field]}")
    for key in ("code_snippet", "suggestion_snippet"):
        require(issue.get(key) is None or isinstance(issue[key], str), f"Invalid {key}")
        result[key] = issue.get(key)
    return result


def validate(cases, records):
    by_id = {}
    valid = {case.id for case in cases}
    for row in records:
        require(isinstance(row, dict), "Each prediction must be an object")
        key = row.get("case_id")
        require(isinstance(key, str) and key in valid, f"Unexpected case: {key}")
        require(key not in by_id, f"Duplicate prediction: {key}")
        require(isinstance(row.get("issues"), list), f"{key}: missing issues array")
        failures = row.get("failed_agents", [])
        require(isinstance(failures, list) and all(isinstance(f, str) and f for f in failures),
                f"{key}: invalid failed_agents")
        elapsed = row.get("elapsed_ms")
        require(elapsed is None or (type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed >= 0),
                f"{key}: invalid elapsed_ms")
        by_id[key] = {"case_id": key, "issues": [normalize(i) for i in row["issues"]],
                      "failed_agents": failures, "elapsed_ms": elapsed}
    missing = valid - by_id.keys()
    require(not missing, f"Missing predictions: {', '.join(sorted(missing))}")
    return [by_id[c.id] for c in cases]


def read_records(path):
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except ValueError as exc:
                raise ValueError(f"{path} line {number}: {exc}") from exc
