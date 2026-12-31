import unittest

from fastapi import HTTPException
from peewee import SqliteDatabase

from app.api.routes.history_routes import delete_review, get_review, list_reviews
from app.db.models import SavedReview, User
from app.models.response_models import ReviewResponse
from app.services.history import save_report
from app.visualizer.review_output import build_structured_review


class TestHistory(unittest.TestCase):
    def setUp(self):
        db = SqliteDatabase(":memory:")
        self.enterContext(db.bind_ctx([User, SavedReview]))
        db.create_tables([User, SavedReview])
        self.addCleanup(db.close)
        self.user = User.create(github_id=1, login="one", access_token_encrypted="test")
        self.other = User.create(github_id=2, login="two", access_token_encrypted="test")
        self.url = "https://github.com/Org/Demo/pull/4/files"
        self.report = ReviewResponse(**build_structured_review("private result", [], {}))

    def test_owner_only_round_trip(self):
        row = save_report(self.user.id, self.url, self.report)
        self.assertNotIn("private result", row.encrypted_report)
        self.assertEqual(get_review(row.id, self.user)["data"], self.report)
        self.assertEqual(list_reviews(1, self.other)["reviews"], [])
        for fn in (get_review, delete_review):
            with self.assertRaises(HTTPException) as error:
                fn(row.id, self.other)
            self.assertEqual(error.exception.status_code, 404)
        delete_review(row.id, self.user)
        self.assertFalse(SavedReview.select().exists())

    def test_newest_first_without_raw_reports(self):
        for _ in range(11):
            save_report(self.user.id, self.url, self.report)
        page = list_reviews(1, self.user)
        self.assertTrue(page["has_next"])
        self.assertEqual(len(page["reviews"]), 10)
        self.assertEqual(page["reviews"][0]["id"], 11)
        self.assertNotIn("encrypted_report", page["reviews"][0])
        self.assertEqual(list_reviews(2, self.user)["reviews"][0]["repo"], "org/demo")

    def test_baseline_skips_partial_truncated_and_unrelated_reviews(self):
        from app.services.history import latest_revision

        self.report.head_sha = "a" * 40
        save_report(self.user.id, self.url, self.report)
        self.report.head_sha = "b" * 40
        save_report(self.other.id, self.url, self.report)
        save_report(self.user.id, self.url.replace("/4/", "/5/"), self.report)
        self.report.failed_agents = ["quality"]
        save_report(self.user.id, self.url, self.report)
        self.report.failed_agents = []
        self.report.truncated = True
        save_report(self.user.id, self.url, self.report)
        self.assertEqual(latest_revision(self.user.id, self.url), "a" * 40)

    def test_search_filters_all_pages_within_one_account(self):
        row = save_report(self.user.id, self.url, self.report)
        row.source = "webhook"
        row.complete = False
        row.issue_count = 3
        row.save()
        for _ in range(11):
            save_report(self.user.id, self.url.replace("/4/", "/41/"), self.report)

        filters = dict(q="Org/DEMO #4", source="webhook", status="partial", findings="with")
        matches = list_reviews(1, self.user, **filters)
        self.assertEqual([r["id"] for r in matches["reviews"]], [row.id])
        self.assertFalse(matches["has_next"])
        self.assertFalse(list_reviews(1, self.other, **filters)["reviews"])
        for key, value in dict(source="manual", status="complete", findings="without", q="#41").items():
            self.assertFalse(list_reviews(1, self.user, **{**filters, key: value})["reviews"])
        self.assertTrue(list_reviews(1, self.user, q="41", findings="without")["has_next"])
        self.assertFalse(list_reviews(1, self.user, q="%")["reviews"])
