"""A conservative, explainable triage label for the current report."""
from collections import Counter

from app.models.response_models import RiskAssessment


def assess_risk(report):
    counts = Counter(issue.severity.strip().upper() for issue in report.issues)
    reasons = []
    if report.failed_agents:
        reasons.append("Missing checks: " + ", ".join(report.failed_agents))
    if report.truncated:
        reasons.append("Only part of the diff fit in the model input.")
    if report.baseline_sha:
        reasons.append("Only changes since the previous review were analyzed.")
    unknown = set(counts) - {"CRITICAL", "HIGH", "MEDIUM", "LOW", "WARNING", "INFO"}
    if unknown:
        reasons.append("Some findings have an unrecognized severity.")
    if reasons:
        return RiskAssessment(level="unrated", reasons=reasons)

    severe = counts["HIGH"] + counts["CRITICAL"]
    moderate = counts["MEDIUM"] + counts["WARNING"]
    if severe:
        reasons.append(f"High or critical findings: {severe}")
    if moderate:
        reasons.append(f"Medium or warning findings: {moderate}")
    if len(report.issues) >= 5:
        reasons.append(f"Total findings: {len(report.issues)}")
    if severe:
        level = "high"
    elif moderate or len(report.issues) >= 5:
        level = "moderate"
    else:
        level = "low"
        reasons.append("No findings." if not counts else "Fewer than five findings, all low or informational.")
    return RiskAssessment(level=level, reasons=reasons)
