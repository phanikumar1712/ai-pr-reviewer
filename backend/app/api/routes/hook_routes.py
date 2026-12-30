"""Opt-in GitHub pull request previews for a connected repository."""
import hashlib
import hmac
import json
import re
import secrets

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from peewee import IntegrityError

from app.core.config import BACKEND_URL
from app.core.logging import logger
from app.db.models import HookRun, Repository, ReviewHook, User
from app.services.auth_service import get_current_user
from app.services.crypto_service import decrypt_token, encrypt_token
from app.services.review_context import ReviewContext
from app.services.review_service import run_pr_review

router = APIRouter(tags=["automatic reviews"])


def owned_repo(repo_id, user):
    repo = Repository.get_or_none(id=repo_id, user=user)
    if repo is None:
        raise HTTPException(404, "Repository not connected")
    return repo


@router.get("/repos/{repo_id}/automation")
def settings(repo_id: int, user: User = Depends(get_current_user)):
    repo = owned_repo(repo_id, user)
    hook = ReviewHook.get_or_none(repository=repo)
    latest = None
    if hook:
        latest = (HookRun.select(HookRun.number, HookRun.status, HookRun.head)
                  .where(HookRun.hook == hook).order_by(HookRun.id.desc()).dicts().first())
    return {"enabled": bool(hook), "latest": latest,
            "url": f"{BACKEND_URL.rstrip('/')}/hooks/github/{repo.id}"}


@router.post("/repos/{repo_id}/automation")
def enable(repo_id: int, user: User = Depends(get_current_user)):
    repo = owned_repo(repo_id, user)
    secret = secrets.token_hex(32)
    try:
        ReviewHook.create(repository=repo, secret=encrypt_token(secret))
    except IntegrityError:
        raise HTTPException(409, "Already enabled. Disable first to replace the secret.")
    return {**settings(repo_id, user), "secret": secret}


@router.delete("/repos/{repo_id}/automation")
def disable(repo_id: int, user: User = Depends(get_current_user)):
    repo = owned_repo(repo_id, user)
    hook = ReviewHook.get_or_none(repository=repo)
    if hook:
        hook.delete_instance(recursive=True)
    return settings(repo_id, user)
