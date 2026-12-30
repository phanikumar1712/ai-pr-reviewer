import hashlib
import hmac
import json
import unittest
from unittest.mock import patch

from fastapi import BackgroundTasks, HTTPException
from peewee import SqliteDatabase
from starlette.requests import Request

from app.api.routes import hook_routes as hooks
from app.db.models import HookRun, Repository, ReviewHook, ReviewSettings, User
from app.services.crypto_service import encrypt_token


class TestHooks(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        db = SqliteDatabase(":memory:")
        models = [User, Repository, ReviewHook, HookRun, ReviewSettings]
        self.enterContext(db.bind_ctx(models))
        db.create_tables(models)
        self.addCleanup(db.close)
        self.user = User.create(github_id=1, login="a", access_token_encrypted=encrypt_token("fixture"))
        self.repo = Repository.create(user=self.user, full_name="a/b", owner="a", name="b", html_url="url")
        self.secret = hooks.enable(self.repo.id, self.user)["secret"]
        self.data = {"action": "opened", "repository": {"full_name": "a/b"}, "number": 2,
                     "pull_request": {"head": {"sha": "a" * 40}, "state": "open"}}
        self.tasks = BackgroundTasks()

    async def deliver(self, key=None):
        body = json.dumps(self.data).encode()
        digest = hmac.new((key or self.secret).encode(), body, hashlib.sha256).hexdigest()

        async def read():
            return {"type": "http.request", "body": body}

        request = Request({"type": "http", "headers": [
            (b"x-github-event", b"pull_request"),
            (b"x-hub-signature-256", ("sha256=" + digest).encode()),
        ]}, read)
        return (await hooks.receive(self.repo.id, request, self.tasks))["status"]

    async def test_signature_and_repository_checks(self):
        with self.assertRaises(HTTPException) as error:
            await self.deliver("wrong")
        self.assertEqual(error.exception.status_code, 401)
        self.data["repository"]["full_name"] = "other/project"
        with self.assertRaises(HTTPException) as error:
            await self.deliver()
        self.assertEqual(error.exception.status_code, 403)
        self.assertFalse(self.tasks.tasks)

    @patch.object(hooks, "run_pr_review")
    async def test_redelivery_does_not_repeat_or_publish(self, review):
        review.return_value.failed_agents = []
        review.return_value.truncated = review.return_value.history_error = False
        self.assertEqual(await self.deliver(), "queued")
        self.assertEqual(await self.deliver(), "duplicate")
        await self.tasks()
        review.assert_awaited_once()
        self.assertFalse(review.await_args.kwargs["post_to_github"])
        self.assertEqual(review.await_args.kwargs["token"], "fixture")
        result = hooks.settings(self.repo.id, self.user)
        self.assertNotIn("secret", result)
        self.assertEqual(result["latest"]["status"], "completed")

    async def test_drafts_and_disabled_hooks_never_start_jobs(self):
        self.data["pull_request"]["draft"] = True
        self.assertEqual(await self.deliver(), "ignored")
        hooks.disable(self.repo.id, self.user)
        with self.assertRaises(HTTPException) as error:
            await self.deliver()
        self.assertEqual(error.exception.status_code, 404)

    async def test_failed_revision_can_be_redelivered_once(self):
        self.assertEqual(await self.deliver(), "queued")
        HookRun.update(status="failed").execute()
        self.tasks = BackgroundTasks()
        self.assertEqual(await self.deliver(), "queued")
        self.assertEqual(await self.deliver(), "duplicate")
        self.assertEqual(len(self.tasks.tasks), 1)
        self.assertEqual(HookRun.select().count(), 1)

    async def test_another_account_cannot_read_or_disable_automation(self):
        other = User.create(github_id=2, login="guest", access_token_encrypted="fixture")
        for action in (hooks.settings, hooks.disable, hooks.enable):
            with self.assertRaises(HTTPException) as error:
                action(self.repo.id, other)
            self.assertEqual(error.exception.status_code, 404)
        self.assertTrue(hooks.settings(self.repo.id, self.user)["enabled"])

    @patch.object(hooks, "run_pr_review")
    async def test_automatic_review_uses_repository_preferences(self, review):
        from app.models.preferences import Preferences
        from app.services.preferences import save_settings

        prefs = Preferences(rules="Check public API compatibility")
        save_settings(self.repo.id, prefs)
        self.assertEqual(await self.deliver(), "queued")
        await self.tasks()
        context = review.await_args.kwargs["context"]
        self.assertEqual(context.preferences, prefs)
        self.assertEqual(context.user_id, self.user.id)
        self.assertFalse(review.await_args.kwargs["post_to_github"])
