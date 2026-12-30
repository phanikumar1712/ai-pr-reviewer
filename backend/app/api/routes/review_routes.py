from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field, StringConstraints
from typing import Annotated, List, Dict
from sse_starlette.sse import EventSourceResponse

from app.core.logging import logger
from app.github.revisions import UnchangedRevision
from app.db.models import User
from app.models.request_models import PullRequestUrl, ReviewRequest
from app.models.response_models import ReviewResponse
from app.services.preferences import settings_for_pr
from app.services.auth_service import get_optional_user
from app.services.crypto_service import decrypt_token
from app.services.review_context import ReviewContext
from app.services.review_service import run_pr_review, stream_pr_review
from app.services.llm_service import review_chat

router = APIRouter()


class ChatRequest(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    history: List[Dict] = Field(default_factory=list)
    issues: List[Dict] = Field(default_factory=list)


def review_options(user, incremental, url):
    if incremental and not user:
        raise HTTPException(401, "Sign in to compare with review history")
    if not user:
        return {}
    prefs = settings_for_pr(user.id, url)
    return {"context": ReviewContext(user.id, incremental=incremental, preferences=prefs)}


@router.post("/review", response_model=ReviewResponse)
async def review_pr(
    data: ReviewRequest,
    user: User | None = Depends(get_optional_user),
):
    options = review_options(user, data.incremental, data.pr_url)
    try:
        token = None
        if user and user.access_token_encrypted:
            token = decrypt_token(user.access_token_encrypted)
        return await run_pr_review(data.pr_url, post_to_github=data.post_to_github, token=token, **options)
    except UnchangedRevision as exc:
        raise HTTPException(409, str(exc)) from exc
    except Exception as e:
        logger.exception("PR review failed")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/review/stream")
async def review_pr_stream(
    pr_url: PullRequestUrl,
    post_to_github: bool = True,
    incremental: bool = False,
    user: User | None = Depends(get_optional_user),
):
    token = None
    if user and user.access_token_encrypted:
        token = decrypt_token(user.access_token_encrypted)

    options = review_options(user, incremental, pr_url)

    async def event_generator():
        try:
            async for event in stream_pr_review(pr_url, post_to_github=post_to_github, token=token, **options):
                yield event
        except Exception as e:
            logger.exception("PR review stream failed")
            yield {"event": "error", "data": str(e)}

    return EventSourceResponse(event_generator())


@router.post("/review/chat")
async def chat_about_review(data: ChatRequest):
    try:
        reply = await review_chat(
            message=data.message,
            history=data.history,
            issues=data.issues,
        )
        return {"response": reply}
    except Exception as e:
        logger.exception("Review chat failed")
        raise HTTPException(status_code=500, detail=str(e)) from e


