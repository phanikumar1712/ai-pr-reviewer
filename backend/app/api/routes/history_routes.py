from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from app.db.models import SavedReview, User
from app.services.auth_service import get_current_user
from app.services.history import read_report

router = APIRouter(prefix="/reviews", tags=["history"])


def owned(review_id, user):
    row = SavedReview.get_or_none(id=review_id, user=user)
    if row is None:
        raise HTTPException(404, "Review not found")
    return row


@router.get("")
def list_reviews(
    page: int = Query(1, ge=1),
    user: User = Depends(get_current_user),
    q: Annotated[str, Query(max_length=150)] = "",
    source: Literal["manual", "webhook"] | None = None,
    status: Literal["complete", "partial"] | None = None,
    findings: Literal["with", "without"] | None = None,
):
    filters = [SavedReview.user == user]
    for term in q.lower().split():
        number = term.removeprefix("#")
        if number.isascii() and number.isdigit() and len(number) <= 18:
            filters.append(SavedReview.number == int(number))
        else:
            filters.append(SavedReview.repo.contains(term))
    if source:
        filters.append(SavedReview.source == source)
    if status:
        filters.append(SavedReview.complete == (status == "complete"))
    if findings:
        filters.append(SavedReview.issue_count > 0 if findings == "with" else SavedReview.issue_count == 0)

    rows = list(SavedReview.select(
        SavedReview.id, SavedReview.repo, SavedReview.number, SavedReview.created_at,
        SavedReview.source, SavedReview.complete, SavedReview.issue_count,
        SavedReview.head_sha, SavedReview.baseline_sha,
    ).where(*filters).order_by(SavedReview.id.desc())
        .offset((page - 1) * 10).limit(11).dicts())
    for row in rows:
        row["created_at"] = row["created_at"].isoformat() + "Z"
    return {"reviews": rows[:10], "has_next": len(rows) > 10}


@router.get("/{review_id}")
def get_review(review_id: int, user: User = Depends(get_current_user)):
    row = owned(review_id, user)
    return {"repo": row.repo, "prNumber": row.number, "data": read_report(row)}


@router.delete("/{review_id}")
def delete_review(review_id: int, user: User = Depends(get_current_user)):
    owned(review_id, user).delete_instance()
    return {"ok": True}
