import hashlib
import json

from app.models.preferences import Preferences
from app.db.models import SavedReview
from app.github.fetch_pr import parse_pr_url
from app.models.response_models import ReviewResponse
from app.services.crypto_service import decrypt_token, encrypt_token


def identity(url):
    pr = parse_pr_url(url)
    return f"{pr['owner']}/{pr['repo']}".lower(), int(pr["pr_number"])


def settings_key(preferences):
    if not preferences or preferences == Preferences():
        return None
    payload = json.dumps(preferences.model_dump(), sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def save_report(user_id, url, report, preferences=None):
    repo, number = identity(url)
    # Keep the comparison key inside the encrypted record, outside the API schema.
    snapshot = report.model_dump(mode="json")
    snapshot["_settings_key"] = settings_key(preferences)
    return SavedReview.create(
        user=user_id, repo=repo, number=number, source=report.source,
        head_sha=report.head_sha, baseline_sha=report.baseline_sha,
        complete=not report.failed_agents and not report.truncated,
        issue_count=report.stats.total_issues,
        encrypted_report=encrypt_token(json.dumps(snapshot)),
    )


def read_report(row):
    return ReviewResponse.model_validate_json(decrypt_token(row.encrypted_report))


def latest_revision(user_id, url, preferences=None):
    repo, number = identity(url)
    row = (SavedReview.select(SavedReview.head_sha, SavedReview.encrypted_report)
            .where(SavedReview.user == user_id, SavedReview.repo == repo,
                   SavedReview.number == number, SavedReview.complete,
                   SavedReview.head_sha.is_null(False))
            .order_by(SavedReview.id.desc()).first())
    if row is None:
        return None
    previous = json.loads(decrypt_token(row.encrypted_report))
    if previous.get("_settings_key") != settings_key(preferences):
        return None
    return row.head_sha
