import unittest
from unittest.mock import patch

from fastapi import HTTPException
from peewee import SqliteDatabase
from pydantic import ValidationError

from app.api.routes.settings_routes import read_settings, reset_settings, update_settings
from app.db.models import Repository, ReviewSettings, User
from app.models.preferences import Preferences
from app.services.preferences import settings_for_pr


class TestPreferences(unittest.TestCase):
    def setUp(self):
        db = SqliteDatabase(":memory:")
        models = [User, Repository, ReviewSettings]
        self.enterContext(db.bind_ctx(models))
        db.create_tables(models)
        self.addCleanup(db.close)
        self.user = User.create(github_id=1, login="one", access_token_encrypted="test")
        self.other = User.create(github_id=2, login="two", access_token_encrypted="test")
        self.repo = Repository.create(user=self.user, full_name="Team/App", owner="Team",
                                      name="App", html_url="url")
        self.url = "https://github.com/team/app/pull/5"

    @patch("app.core.config.REVIEW_MODELS", ("fixture/model",))
    def test_round_trip_replace_and_reset(self):
        prefs = Preferences(rules=" Check imports ", models={"security": "fixture/model"})
        update_settings(self.repo.id, prefs, self.user)
        self.assertNotIn("Check imports", ReviewSettings.get().encrypted_settings)
        self.assertEqual(settings_for_pr(self.user.id, self.url), prefs)
        self.assertEqual(settings_for_pr(self.other.id, self.url), Preferences())
        update_settings(self.repo.id, Preferences(rules="New rules"), self.user)
        self.assertEqual(ReviewSettings.select().count(), 1)
        self.assertEqual(read_settings(self.repo.id, self.user)["preferences"].rules, "New rules")
        reset_settings(self.repo.id, self.user)
        self.assertEqual(settings_for_pr(self.user.id, self.url), Preferences())

    def test_owner_checks(self):
        for fn, args in [(read_settings, ()), (reset_settings, ()), (update_settings, (Preferences(),))]:
            with self.assertRaises(HTTPException) as error:
                fn(self.repo.id, *args, self.other)
            self.assertEqual(error.exception.status_code, 404)

    def test_reject_unknown_agents_unlisted_models_and_oversize_rules(self):
        with self.assertRaises(HTTPException) as error:
            update_settings(self.repo.id, Preferences(models={"quality": "unlisted"}), self.user)
        self.assertEqual(error.exception.status_code, 422)
        for fields in ({"models": {"missing": "model"}}, {"rules": "a" * 2001}, {"typo": 1}):
            with self.assertRaises(ValidationError):
                Preferences(**fields)

    def test_removed_model_is_no_longer_forwarded(self):
        with patch("app.core.config.REVIEW_MODELS", ("fixture/removed",)):
            prefs = Preferences(models={"quality": "fixture/removed"}, rules="Keep this")
            update_settings(self.repo.id, prefs, self.user)
        with patch("app.core.config.REVIEW_MODELS", ()):
            self.assertEqual(settings_for_pr(self.user.id, self.url), Preferences(rules="Keep this"))
