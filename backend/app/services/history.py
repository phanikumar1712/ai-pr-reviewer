from app.db.models import SavedReview
from app.github.fetch_pr import parse_pr_url
from app.models.response_models import ReviewResponse
from app.services.crypto_service import decrypt_token, encrypt_token


def identity(url):
    pr = parse_pr_url(url)
    return f"{pr['owner']}/{pr['repo']}".lower(), int(pr["pr_number"])


def save_report(user_id, url, report):
    repo, number = identity(url)
    return SavedReview.create(
        user=user_id, repo=repo, number=number, source=report.source,
        head_sha=report.head_sha, baseline_sha=report.baseline_sha,
        complete=not report.failed_agents and not report.truncated,
        issue_count=report.stats.total_issues,
        encrypted_report=encrypt_token(report.model_dump_json()),
    )


def read_report(row):
    return ReviewResponse.model_validate_json(decrypt_token(row.encrypted_report))


def latest_revision(user_id, url):
    repo, number = identity(url)
    return (SavedReview.select(SavedReview.head_sha)
            .where(SavedReview.user == user_id, SavedReview.repo == repo,
                   SavedReview.number == number, SavedReview.complete,
                   SavedReview.head_sha.is_null(False))
            .order_by(SavedReview.id.desc()).scalar())
