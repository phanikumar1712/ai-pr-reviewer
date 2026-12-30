from peewee import fn

from app.db.models import Repository, ReviewSettings
from app.models.preferences import Preferences
from app.services.crypto_service import decrypt_token, encrypt_token
from app.services.history import identity


def load_settings(repo_id):
    row = ReviewSettings.get_or_none(repository=repo_id)
    if row is None:
        return Preferences()
    prefs = Preferences.model_validate_json(decrypt_token(row.encrypted_settings))
    allowed = available_models()
    prefs.models = {agent: model for agent, model in prefs.models.items() if model in allowed}
    return prefs


def save_settings(repo_id, prefs):
    encrypted = encrypt_token(prefs.model_dump_json())
    (ReviewSettings.insert(repository=repo_id, encrypted_settings=encrypted)
     .on_conflict(conflict_target=[ReviewSettings.repository],
                  update={ReviewSettings.encrypted_settings: encrypted})
     .execute())


def settings_for_pr(user_id, url):
    name, _ = identity(url)
    repo = Repository.get_or_none(Repository.user == user_id, fn.LOWER(Repository.full_name) == name)
    return load_settings(repo.id) if repo else Preferences()


def available_models():
    from app.core.config import REVIEW_MODELS
    from app.core.constants import OPENROUTER_MODEL

    return list(dict.fromkeys([OPENROUTER_MODEL, *REVIEW_MODELS]))
