from collections import Counter, defaultdict
from dataclasses import asdict
from math import ceil
from statistics import mean

from app.core.constants import SUPPORTED_CATEGORIES, SUPPORTED_SEVERITIES
from evaluation.dataset import VERSION, fingerprint
from evaluation.matching import match
from evaluation.predictions import validate


SCORING_VERSION = 1


def ratio(n, d):
    return n / d if d else None


def scores(counts):
    tp, fp, fn = (counts[key] for key in ("tp", "fp", "fn"))
    return {
        "tp": tp, "fp": fp, "fn": fn, "support": tp + fn,
        "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    }


def evaluate(cases, predictions):
    records = validate(cases, predictions)
    total = Counter()
    categories = {name: Counter() for name in SUPPORTED_CATEGORIES}
    languages = defaultdict(Counter)
    severity = {name: Counter() for name in SUPPORTED_SEVERITIES}
    failures = Counter()
    latencies = []
    details = []

    for case, row in zip(cases, records, strict=True):
        issues = row["issues"]
        pairs, lines = match(case, issues)
        assigned = set(pairs.values())
        counts = Counter()
        matches = []
        misses = []
        extras = []
        for j, label in enumerate(case.expected):
            category = categories[label.category]
            matrix = severity[label.severity]
            if j not in pairs:
                counts["fn"] += 1
                category["fn"] += 1
                matrix["missed"] += 1
                misses.append(asdict(label))
                continue
            i = pairs[j]
            issue = issues[i]
            counts["tp"] += 1
            category["tp"] += 1
            matrix[issue["severity"]] += 1
            total["correct_severity"] += issue["severity"] == label.severity
            total["correct_line"] += lines[i] == label.line
            matches.append({"expected": asdict(label), "prediction": issue, "line": lines[i]})
        for i, issue in enumerate(issues):
            if i not in assigned:
                counts["fp"] += 1
                categories[issue["category"]]["fp"] += 1
                extras.append(issue)

        failed = sorted(set(row["failed_agents"]))
        failures.update(failed)
        complete = not failed
        exact = complete and not misses and not extras
        total["complete"] += complete
        total["exact"] += exact
        if not case.expected:
            total["clean"] += 1
            total["clean_flagged"] += bool(issues)
            total["clean_pass"] += complete and not issues
        if row["elapsed_ms"] is not None:
            latencies.append(row["elapsed_ms"])
        total.update(counts)
        languages[case.language].update(counts)
        details.append({
            "case_id": case.id, "language": case.language, "split": case.split,
            "diff": case.diff, "exact": exact, "failed_agents": failed,
            "elapsed_ms": row["elapsed_ms"], "counts": scores(counts),
            "matches": matches, "misses": misses, "extras": extras,
        })

    by_category = {k: scores(v) for k, v in categories.items()}
    supported = [s["f1"] for s in by_category.values() if s["support"]]
    urgent = [severity[s] for s in ("HIGH", "CRITICAL")]
    high_count = sum(sum(c.values()) for c in urgent)
    high_missed = sum(c["missed"] for c in urgent)
    latencies.sort()
    overall = {
        **scores(total), "cases": len(cases), "completed_cases": total["complete"],
        "completion_rate": ratio(total["complete"], len(cases)),
        "macro_f1": mean(supported) if supported else None,
        "exact_case_rate": ratio(total["exact"], len(cases)),
        "clean_cases": total["clean"], "clean_cases_flagged": total["clean_flagged"],
        "clean_false_alarm_rate": ratio(total["clean_flagged"], total["clean"]),
        "clean_pass_rate": ratio(total["clean_pass"], total["clean"]),
        "high_priority_count": high_count, "high_priority_missed": high_missed,
        "high_priority_recall": ratio(high_count - high_missed, high_count),
        "severity_accuracy": ratio(total["correct_severity"], total["tp"]),
        "line_accuracy": ratio(total["correct_line"], total["tp"]),
        "timed_cases": len(latencies),
        "mean_ms": mean(latencies) if latencies else None,
        "p95_ms": latencies[ceil(.95 * len(latencies)) - 1] if latencies else None,
    }
    return {
        "dataset_version": VERSION, "dataset_sha256": fingerprint(cases),
        "scoring_version": SCORING_VERSION, "overall": overall, "by_category": by_category,
        "by_language": {k: scores(v) for k, v in languages.items()},
        "severity_matrix": {k: dict(v) for k, v in severity.items()},
        "failed_agents": dict(failures), "cases": details,
    }
