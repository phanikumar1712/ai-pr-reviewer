from typing import get_args

from fastapi import APIRouter, Depends, HTTPException

from app.db.models import Repository, ReviewSettings, User
from app.models.preferences import Agent, Preferences
from app.services.auth_service import get_current_user
from app.services.preferences import available_models, load_settings, save_settings

router = APIRouter(prefix="/repos", tags=["review settings"])


def check_owner(repo_id, user):
    if not Repository.get_or_none(id=repo_id, user=user):
        raise HTTPException(404, "Repository not connected")


def describe(prefs):
    return {"preferences": prefs, "agents": get_args(Agent), "available_models": available_models()}


@router.get("/{repo_id}/settings")
def read_settings(repo_id: int, user: User = Depends(get_current_user)):
    check_owner(repo_id, user)
    return describe(load_settings(repo_id))


@router.put("/{repo_id}/settings")
def update_settings(repo_id: int, body: Preferences, user: User = Depends(get_current_user)):
    check_owner(repo_id, user)
    if set(body.models.values()).difference(available_models()):
        raise HTTPException(422, "Select a model enabled on this server")
    save_settings(repo_id, body)
    return describe(body)


@router.delete("/{repo_id}/settings")
def reset_settings(repo_id: int, user: User = Depends(get_current_user)):
    check_owner(repo_id, user)
    ReviewSettings.delete().where(ReviewSettings.repository == repo_id).execute()
    return describe(Preferences())
