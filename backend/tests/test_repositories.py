import unittest
from unittest.mock import patch

from fastapi import HTTPException
from peewee import SqliteDatabase

from app.api.routes import repo_routes as routes
from app.db.models import User, Repository, SyncJob, ReviewHook, HookRun, ReviewSettings


class TestRepositoryRoutes(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        db = SqliteDatabase(":memory:")
        models = [User, Repository, SyncJob, ReviewHook, HookRun, ReviewSettings]
        self.enterContext(db.bind_ctx(models))
        db.create_tables(models)
        self.addCleanup(db.close)
        self.user = User.create(github_id=1, login="owner", access_token_encrypted="fake")
        self.enterContext(patch.object(routes, "decrypt_token", return_value="fixture"))

    async def test_invalid_repository_paths_are_rejected_locally(self):
        for raw in ("", "a/..", "../repo", "a/b/pull/1", "https://example.com/a/b"):
            with self.subTest(raw=raw), self.assertRaises(HTTPException) as error:
                await routes.connect_repo(routes.ConnectRepoRequest(url=raw), self.user)
            self.assertEqual(error.exception.status_code, 422)

    @patch.object(routes, "fetch_repo")
    async def test_connect_uses_canonical_name_and_handles_duplicates(self, fetch):
        fetch.return_value = dict(full_name="Team/Project", owner={"login": "Team"},
                                  name="Project", private=False, html_url="https://github.com/Team/Project")
        body = routes.ConnectRepoRequest(url="https://github.com/team/project.git")
        with patch.object(routes, "run_repo_sync"):
            await routes.connect_repo(body, self.user)
        fetch.assert_awaited_once_with("fixture", "team/project")
        for name in ("TEAM/project", "Team/alias"):
            with self.assertRaises(HTTPException) as error:
                await routes.connect_repo(routes.ConnectRepoRequest(full_name=name), self.user)
            self.assertEqual(error.exception.status_code, 409)
        self.assertEqual(Repository.select().count(), 1)
        self.assertEqual(SyncJob.select().count(), 1)

    @patch.object(routes, "fetch_repo")
    async def test_queue_failure_rolls_back_connection(self, fetch):
        fetch.return_value = dict(full_name="a/b", owner={"login": "a"}, name="b",
                                  private=False, html_url="https://github.com/a/b")
        with patch.object(SyncJob, "create", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            await routes.connect_repo(routes.ConnectRepoRequest(full_name="a/b"), self.user)
        self.assertFalse(Repository.select().exists())

    async def test_repository_operations_are_scoped_to_the_owner(self):
        other = User.create(github_id=2, login="guest", access_token_encrypted="other")
        repo = Repository.create(user=self.user, full_name="a/b", owner="a", name="b",
                                 html_url="https://github.com/a/b")
        SyncJob.create(repository=repo)
        self.assertEqual(routes.list_connected(other)["repos"], [])
        for handler in (routes.sync_status, routes.disconnect_repo):
            with self.assertRaises(HTTPException) as error:
                handler(repo.id, other)
            self.assertEqual(error.exception.status_code, 404)
        with self.assertRaises(HTTPException) as error:
            await routes.repo_pulls(repo.id, "open", 1, other)
        self.assertEqual(error.exception.status_code, 404)
        self.assertEqual(routes.sync_status(repo.id, self.user)["job"]["status"], "queued")
        routes.disconnect_repo(repo.id, self.user)
        self.assertFalse(SyncJob.select().exists())

    @patch.object(routes, "list_user_repos")
    async def test_filtered_empty_page_can_still_have_a_next_page(self, fetch):
        fetch.return_value = ([{"full_name": "a/b", "private": False}], True)
        data = await routes.available_repos(2, "other", self.user)
        self.assertEqual(data, {"page": 2, "repos": [], "has_next": True})
        fetch.assert_awaited_once_with("fixture", page=2)

    @patch.object(routes, "list_pull_requests")
    async def test_forward_pull_state_and_page(self, fetch):
        repo = Repository.create(user=self.user, full_name="a/b", owner="a", name="b",
                                 html_url="https://github.com/a/b")
        fetch.return_value = ([], False)
        data = await routes.repo_pulls(repo.id, "closed", 3, self.user)
        fetch.assert_awaited_once_with("fixture", "a/b", state="closed", page=3)
        self.assertFalse(data["has_next"])
