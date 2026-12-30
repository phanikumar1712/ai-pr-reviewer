import unittest
from unittest.mock import patch

from fastapi import HTTPException
from peewee import SqliteDatabase

from app.api.routes import repo_routes as routes
from app.db.models import User, Repository, SyncJob


class TestRepositoryRoutes(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        db = SqliteDatabase(":memory:")
        models = [User, Repository, SyncJob]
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
