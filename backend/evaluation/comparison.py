from evaluation.dataset import require

HIGHER = ("precision", "recall", "f1", "macro_f1", "high_priority_recall", "severity_accuracy",
          "line_accuracy", "completion_rate", "exact_case_rate", "clean_pass_rate")
LOWER = ("clean_false_alarm_rate", "mean_ms", "p95_ms")


def compare(current, previous):
    for key in ("dataset_sha256", "scoring_version"):
        require(current[key] == previous[key], f"Cannot compare different {key} values")
    deltas = {}
    for name in HIGHER + LOWER:
        new, old = current["overall"][name], previous["overall"][name]
        if new is not None and old is not None:
            deltas[name] = new - old
    changes = {"improved": [], "regressed": []}
    old_cases = {case["case_id"]: case["exact"] for case in previous["cases"]}
    for case in current["cases"]:
        key = case["case_id"]
        if case["exact"] != old_cases[key]:
            changes["improved" if case["exact"] else "regressed"].append(key)
    return {"previous": previous["run"], "delta": deltas, **changes}


def gate(report, minimum_f1=None, maximum_false_alarm=None, maximum_f1_drop=None):
    scores = report["overall"]
    errors = []
    if scores["completion_rate"] != 1:
        errors.append("One or more reviewers failed")
    if minimum_f1 is not None and (scores["f1"] is None or scores["f1"] < minimum_f1):
        errors.append(f"F1 below {minimum_f1}")
    if maximum_false_alarm is not None:
        rate = scores["clean_false_alarm_rate"]
        if rate is None or rate > maximum_false_alarm:
            errors.append(f"Clean false alarm rate exceeds {maximum_false_alarm}")
    if maximum_f1_drop is not None:
        delta = report["comparison"]["delta"].get("f1")
        if delta is None or delta < -maximum_f1_drop - 1e-12:
            errors.append(f"F1 dropped more than {maximum_f1_drop}")
    return errors
