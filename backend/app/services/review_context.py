from dataclasses import dataclass, field

from app.models.preferences import Preferences
from app.core.constants import MAX_DIFF_LENGTH
from app.core.logging import logger
from app.services.risk import assess_risk
from app.services.history import save_report


@dataclass
class ReviewContext:
    user_id: int
    incremental: bool = False
    source: str = "manual"
    head_sha: str | None = None
    baseline_sha: str | None = None

    preferences: Preferences = field(default_factory=Preferences)

    def record(self, url, report):
        try:
            save_report(self.user_id, url, report, self.preferences)
        except Exception:
            logger.exception("Could not save review")
            report.history_error = True


def finalize(report, context, url, diff):
    report.truncated = len(diff) > MAX_DIFF_LENGTH
    if context:
        report.head_sha = context.head_sha
        report.baseline_sha = context.baseline_sha
        report.source = context.source
        report.custom_rules = bool(context.preferences.rules)
        report.model_overrides = context.preferences.models.copy()
    report.risk = assess_risk(report)
    if context:
        context.record(url, report)
    return report
