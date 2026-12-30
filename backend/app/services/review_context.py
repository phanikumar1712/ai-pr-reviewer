from dataclasses import dataclass

from app.core.constants import MAX_DIFF_LENGTH
from app.core.logging import logger
from app.services.history import save_report


@dataclass
class ReviewContext:
    user_id: int
    source: str = "manual"
    head_sha: str | None = None
    baseline_sha: str | None = None

    def record(self, url, report):
        report.head_sha = self.head_sha
        report.baseline_sha = self.baseline_sha
        report.source = self.source
        try:
            save_report(self.user_id, url, report)
        except Exception:
            logger.exception("Could not save review")
            report.history_error = True


def finalize(report, context, url, diff, submitted):
    report.truncated = len(diff) > MAX_DIFF_LENGTH
    report.submitted = submitted
    if context:
        context.record(url, report)
    return report
