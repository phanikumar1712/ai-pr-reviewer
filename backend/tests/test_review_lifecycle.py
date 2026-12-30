"""Exercise real routes, graph, session, and SQLite without external writes."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from peewee import SqliteDatabase

from app.db.models import SavedReview, User, Repository, ReviewSettings
from app.main import app
from app.services.auth_service import create_session_token
from app.services.crypto_service import encrypt_token

DIFF = """diff --git a/demo.py b/demo.py
--- a/demo.py
+++ b/demo.py
@@ -1,3 +1,3 @@
 before
-old()
+bug()
 after
"""


class TestReviewLifecycle(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        db = SqliteDatabase(str(Path(folder) / "reviews.db"))
        self.enterContext(db.bind_ctx([User, SavedReview, Repository, ReviewSettings]))
        db.create_tables([User, SavedReview, Repository, ReviewSettings])
        self.addCleanup(db.close)
        user = User.create(github_id=11, login="tester", access_token_encrypted=encrypt_token("fixture"))
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.client.cookies.set("session", create_session_token(user))
        self.payload = {"pr_url": "https://github.com/team/demo/pull/7"}
        self.head = self.enterContext(patch("app.services.review_service.read_head", return_value="a" * 40))
        self.enterContext(patch("app.services.review_service.fetch_pr_diff", return_value=DIFF))
        self.enterContext(patch.dict("os.environ", STATIC_ANALYSIS_ROOT=""))
        self.post = self.enterContext(patch("app.github.review_pr.github_post"))
        llm = self.enterContext(patch("app.services.llm_service.llm"))
        self.model = llm.ainvoke = AsyncMock(return_value=SimpleNamespace(content=json.dumps([{
            "file": "demo.py", "severity": "HIGH", "category": "QUALITY",
            "issue": "Bug", "suggestion": "Fix", "code_snippet": "bug()",
            "suggestion_snippet": "fix()",
        }])))

    def test_post_reopen_then_stream_incremental(self):
        result = self.client.post("/review", json=self.payload)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertTrue(result.json()["submitted"])
        self.post.assert_called_once()
        self.assertEqual(self.post.call_args.args[1]["comments"][0]["line"], 2)
        rows = self.client.get("/reviews").json()["reviews"]
        saved = self.client.get(f"/reviews/{rows[0]['id']}").json()["data"]
        self.assertEqual(saved, result.json())
        self.assertEqual(saved["risk"]["level"], "high")
        self.assertIn("+fix()", saved["files_with_issues"][0]["issues"][0]["patch"])
        self.head.return_value = "b" * 40
        with patch("app.services.review_service.compare_diff", return_value=DIFF) as compare:
            stream = self.client.get("/review/stream", params={**self.payload, "incremental": True})
        self.assertIn("event: complete", stream.text)
        compare.assert_called_once_with(self.payload["pr_url"], "fixture", "a" * 40, "b" * 40)
        self.post.assert_called_once()
        rows = self.client.get("/reviews").json()["reviews"]
        delta = self.client.get(f"/reviews/{rows[0]['id']}").json()["data"]
        self.assertEqual(delta["risk"]["level"], "unrated")
        self.assertEqual(rows[0]["baseline_sha"], "a" * 40)
        self.assertEqual(rows[0]["head_sha"], "b" * 40)
        self.assertEqual(len(rows), 2)

    def test_first_incremental_request_falls_back_to_full_preview(self):
        result = self.client.post("/review", json={**self.payload, "incremental": True})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertIsNone(result.json()["baseline_sha"])
        self.assertFalse(result.json()["submitted"])
        self.post.assert_not_called()
        self.model.reset_mock()
        unchanged = self.client.post("/review", json={**self.payload, "incremental": True})
        self.assertEqual(unchanged.status_code, 409)
        self.model.assert_not_awaited()

    def test_custom_rules_reach_specialists_for_post_and_stream(self):
        user = User.get()
        repo = Repository.create(user=user, full_name="team/demo", name="demo",
                                 owner="team", html_url="url")
        url = f"/repos/{repo.id}/settings"
        rule = "Check {module} naming and test coverage"
        self.assertEqual(self.client.put(url, json={"rules": rule}).status_code, 200)
        payload = {**self.payload, "post_to_github": False}
        for method, endpoint, args in [
            (self.client.post, "/review", {"json": payload}),
            (self.client.get, "/review/stream", {"params": payload}),
        ]:
            self.model.reset_mock()
            result = method(endpoint, **args)
            self.assertEqual(result.status_code, 200)
            self.assertEqual(sum(rule in call.args[0] for call in self.model.await_args_list), 5)
            self.assertNotIn(rule, result.text)
        self.assertEqual(self.client.delete(url).status_code, 200)
        self.model.reset_mock()
        self.client.post("/review", json=payload)
        self.assertFalse(any(rule in call.args[0] for call in self.model.await_args_list))

    @patch("app.core.config.REVIEW_MODELS", ("fixture/security", "fixture/summary"))
    def test_model_selection_is_local_to_the_connected_repo(self):
        repo = Repository.create(user=User.get(), full_name="team/demo", name="demo",
                                 owner="team", html_url="url")
        models = {"security": "fixture/security", "summary": "fixture/summary"}
        saved = self.client.put(f"/repos/{repo.id}/settings", json={"models": models})
        self.assertEqual(saved.status_code, 200)
        result = self.client.post("/review", json={**self.payload, "post_to_github": False})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["model_overrides"], models)
        choices = [call.kwargs.get("model") for call in self.model.await_args_list]
        self.assertCountEqual(choices, [*models.values(), None, None, None, None])
        self.model.reset_mock()
        other = {"pr_url": "https://github.com/team/other/pull/7", "post_to_github": False}
        self.client.post("/review", json=other)
        self.assertTrue(all("model" not in call.kwargs for call in self.model.await_args_list))

    def test_changed_conventions_force_a_new_full_preview_even_on_same_commit(self):
        repo = Repository.create(user=User.get(), full_name="team/demo", name="demo",
                                 owner="team", html_url="url")
        payload = {**self.payload, "incremental": True}
        self.assertEqual(self.client.post("/review", json=payload).status_code, 200)
        path = f"/repos/{repo.id}/settings"
        self.client.put(path, json={"rules": "New convention"})
        refreshed = self.client.post("/review", json=payload)
        self.assertEqual(refreshed.status_code, 200)
        self.assertIsNone(refreshed.json()["baseline_sha"])
        self.assertTrue(refreshed.json()["custom_rules"])
        self.assertNotIn("_settings_key", refreshed.text)
        self.assertEqual(self.client.post("/review", json=payload).status_code, 409)
        self.client.delete(path)
        self.assertEqual(self.client.post("/review", json=payload).status_code, 200)
        self.post.assert_not_called()

    @patch("app.agents.summary_agent.generate_summary_text", side_effect=RuntimeError("offline"))
    def test_summary_fallback_keeps_rated_findings(self, summary):
        result = self.client.post("/review", json={**self.payload, "post_to_github": False})
        body = result.json()
        self.assertTrue(body["summary_fallback"])
        self.assertEqual(body["risk"]["level"], "high")
        self.assertEqual(body["stats"]["total_issues"], 1)
