"""Self-contained, escaped evaluation reports with case-level evidence."""
from html import escape
from pathlib import Path

METRICS = {
    "precision": "Precision", "recall": "Recall", "f1": "Micro F1", "macro_f1": "Macro F1",
    "high_priority_recall": "High and critical recall", "clean_false_alarm_rate": "Clean false alarms",
    "severity_accuracy": "Severity accuracy", "line_accuracy": "Line accuracy",
    "completion_rate": "Completed cases", "exact_case_rate": "Exact detection",
}


def percent(value):
    return "—" if value is None else f"{value:.1%}"


def summary(report):
    stats = report["overall"]
    result = [f"## {report['run']['name']} · {report['run']['split']}",
              f"{stats['cases']} cases · {stats['tp']} matched · {stats['fp']} extra · {stats['fn']} missed",
              "", "| Metric | Result |", "| --- | ---: |"]
    result.extend(f"| {title} | {percent(stats[key])} |" for key, title in METRICS.items())
    if stats["p95_ms"] is not None:
        result.append(f"| P95 latency | {stats['p95_ms']:.0f} ms |")
    for field in ("by_category", "by_language"):
        result.extend(["", "| Group | Matched | Extra | Missed | Precision | Recall | F1 |",
                       "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for name, values in report[field].items():
            result.append(f"| {name} | {values['tp']} | {values['fp']} | {values['fn']} | "
                          + " | ".join(percent(values[k]) for k in ("precision", "recall", "f1")) + " |")
    if "comparison" in report:
        changes = report["comparison"]
        result.append("\n### Changes from the previous run")
        for key, delta in changes["delta"].items():
            change = f"{delta:+.1f} ms" if key.endswith("_ms") else f"{100 * delta:+.2f} pp"
            result.append(f"- {METRICS.get(key, key)} {change}")
        for key in ("improved", "regressed"):
            result.append(f"- {key.title()} cases {', '.join(changes[key]) or '—'}")
    result.extend(["", *report["gate_errors"]])
    return "\n".join(result) + "\n"


def case_html(row):
    def finding(title, text, category, severity, file):
        return f"<p><b>{title}</b> · {escape(category)} · {escape(severity)} · {escape(file)}<br>{escape(text)}</p>"

    flags = ["exact"] if row["exact"] else []
    parts = []
    if row["failed_agents"]:
        flags.append("failed")
        parts.append("<p>Failed agents · " + escape(", ".join(row["failed_agents"])) + "</p>")
    for match in row["matches"]:
        label, pred = match["expected"], match["prediction"]
        correct = match["line"] == label["line"] and pred["severity"] == label["severity"]
        if not correct:
            flags.append("mismatch")
        parts.append(finding("Matched", pred["issue"], pred["category"], pred["severity"], pred["file"]))
        parts.append(f"<small>Expected {escape(label['severity'])} on line {label['line']} · "
                     f"Located on {match['line'] or 'no line'} · {escape(label['reason'])}</small>")
    for label in row["misses"]:
        flags.append("missed")
        parts.append(finding("Missed", label["reason"], label["category"], label["severity"], label["file"]))
    for pred in row["extras"]:
        flags.append("extra")
        parts.append(finding("Extra", pred["issue"], pred["category"], pred["severity"], pred["file"]))
    tags = ' '.join(dict.fromkeys(flags))
    return (f'<details data-flags="{tags}"><summary>{escape(row["case_id"])} <small>{tags}</small></summary>'
            + "".join(parts) + "<pre>" + escape(row["diff"]) + "</pre></details>")


def html_report(report):
    run, overall = report["run"], report["overall"]
    cards = "".join(f"<article>{name}<strong>{percent(overall[key])}</strong></article>"
                    for key, name in METRICS.items())
    rows = []
    for field in ("by_category", "by_language"):
        for name, values in report[field].items():
            rows.append(f'<tr><th>{escape(name.title())}</th><td>{values["tp"]}</td><td>{values["fp"]}</td>'
                        f'<td>{values["fn"]}</td><td>{percent(values["f1"])}</td>'
                        f'<td><meter min="0" max="1" value="{values["f1"] or 0}"></meter></td></tr>')
    template = Path(__file__).with_name("report.html").read_text(encoding="utf-8")
    return template.format(
        title=escape(run["name"]), split=escape(run["split"]), version=escape(report["dataset_version"]),
        count=overall["cases"], tp=overall["tp"], fp=overall["fp"], fn=overall["fn"],
        cards=cards, groups="".join(rows), cases="".join(map(case_html, report["cases"])),
        status=escape(" · ".join(report["gate_errors"])),
        appendix=escape(summary(report)),
    )
