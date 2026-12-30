"""Opt-in GitHub pull request previews for a connected repository."""
import hashlib
import hmac
import json
import re
import secrets

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from peewee import IntegrityError

from app.core.config import WEBHOOK_BASE_URL
from app.core.logging import logger
from app.db.models import HookRun, Repository, ReviewHook, User
from app.services.auth_service import get_current_user
from app.services.crypto_service import decrypt_token, encrypt_token
from app.services.preferences import load_settings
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
            "url": f"{WEBHOOK_BASE_URL.rstrip('/')}/hooks/github/{repo.id}"}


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


async def run_preview(run_id, head, hook_secret):
    run = HookRun.get_or_none(id=run_id, head=head)
    if not run or run.hook.secret != hook_secret:
        return
    repo = run.hook.repository
    run.status = "running"
    run.save()
    try:
        report = await run_pr_review(
            f"https://github.com/{repo.full_name}/pull/{run.number}",
            post_to_github=False, token=decrypt_token(repo.user.access_token_encrypted),
            context=ReviewContext(repo.user_id, source="webhook", head_sha=head,
                                  preferences=load_settings(repo.id)),
        )
        run.status = "partial" if report.failed_agents or report.truncated else "completed"
        if report.history_error:
            run.status = "failed"
    except Exception:
        logger.exception("Automatic preview failed for run %s", run.id)
        run.status = "failed"
    HookRun.update(status=run.status).where(
        HookRun.id == run.id, HookRun.head == head, HookRun.hook == run.hook_id
    ).execute()


@router.post("/hooks/github/{repo_id}", status_code=202)
async def receive(repo_id: int, request: Request, tasks: BackgroundTasks):
    hook = ReviewHook.get_or_none(repository=repo_id)
    if not hook:
        raise HTTPException(404, "Webhook disabled")
    body = await request.body()
    secret = decrypt_token(hook.secret).encode()
    expected = "sha256=" + hmac.new(secret, body, hashlib.sha256).hexdigest()
    signature = request.headers.get("x-hub-signature-256", "")
    if not hmac.compare_digest(expected.encode(), signature.encode()):
        raise HTTPException(401, "Invalid delivery signature")

    if request.headers.get("x-github-event") != "pull_request":
        return {"status": "ignored"}
    try:
        data = json.loads(body)
        if data["action"] not in {"opened", "reopened", "synchronize", "ready_for_review"}:
            return {"status": "ignored"}
        pr = data["pull_request"]
        if pr.get("draft") or pr.get("state") != "open":
            return {"status": "ignored"}
        name = data["repository"]["full_name"]
        number = data["number"]
        head = pr["head"]["sha"]
        if not isinstance(name, str) or type(number) is not int or number < 1 or not re.fullmatch("[a-f0-9]{40}", head):
            raise ValueError()
    except (KeyError, ValueError, TypeError, AttributeError):
        raise HTTPException(400, "Malformed pull request event")
    if name.lower() != hook.repository.full_name.lower():
        raise HTTPException(403, "Repository mismatch")
    try:
        run = HookRun.create(hook=hook, number=number, head=head)
    except IntegrityError:
        # A GitHub redelivery may retry a failed run, but never a completed one.
        updated = HookRun.update(status="queued").where(
            HookRun.hook == hook, HookRun.number == number,
            HookRun.head == head, HookRun.status == "failed",
        ).execute()
        if not updated:
            return {"status": "duplicate"}
        run = HookRun.get(hook=hook, number=number, head=head)
    tasks.add_task(run_preview, run.id, head, hook.secret)
    return {"status": "queued"}
