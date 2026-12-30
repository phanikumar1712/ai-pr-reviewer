import json
import os
import unittest
from unittest.mock import AsyncMock, patch

from app.services.review_service import stream_pr_review


class TestReviewStream(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.pr_url = "https://github.com/acme/repo/pull/42"
        self.enterContext(patch.dict(os.environ, STATIC_ANALYSIS_ROOT=""))
        self.enterContext(patch(
            "app.services.review_service.fetch_pr_diff",
            return_value="diff --git a/example.py b/example.py",
        ))
        self.post = self.enterContext(patch("app.services.review_service.create_pr_review"))
        self.agents = {}
        for name in ("security", "quality", "performance", "testing", "architecture"):
            self.agents[name] = self.enterContext(patch(
                f"app.agents.{name}_agent.{name}_agent",
                new_callable=AsyncMock,
                return_value={f"{name}_issues": []},
            ))
        self.summary = self.enterContext(patch(
            "app.agents.summary_agent.summary_agent",
            new_callable=AsyncMock,
            return_value={"final_summary": "Reviewed", "all_issues": [], "folder_tree": {}},
        ))

    async def test_partial_failure_still_returns_a_report_in_preview_mode(self):
        self.agents["quality"].side_effect = RuntimeError("Unavailable")
        with self.assertLogs(level="WARNING"):
            events = [event async for event in stream_pr_review(self.pr_url, post_to_github=False)]

        self.assertIn({"event": "agent_failed", "data": "quality"}, events)
        self.assertCountEqual(
            [event["data"] for event in events if event["event"] == "agent_done"],
            ["security", "performance", "testing", "architecture"],
        )
        self.assertEqual(events[-1]["event"], "complete")
        self.assertEqual(json.loads(events[-1]["data"])["summary"], "Reviewed")
        self.post.assert_not_called()

    async def test_all_agents_failing_stops_before_summary_or_github_submission(self):
        for agent in self.agents.values():
            agent.side_effect = RuntimeError("Unavailable")
        with self.assertLogs(level="WARNING"):
            events = [event async for event in stream_pr_review(self.pr_url)]

        self.assertEqual(events[-1]["event"], "error")
        self.assertIn("All review agents failed", events[-1]["data"])
        self.summary.assert_not_awaited()
        self.post.assert_not_called()

    async def test_partial_stream_cannot_approve_a_pull_request(self):
        self.agents["security"].side_effect = RuntimeError("Unavailable")
        events = [event async for event in stream_pr_review(self.pr_url)]
        self.assertEqual(json.loads(events[-1]["data"])["failed_agents"], ["security"])
        self.assertNotIn("github_post_start", [event["data"] for event in events])
        self.post.assert_not_called()

    async def test_partial_graph_cannot_approve_a_pull_request(self):
        from app.services.review_service import run_pr_review

        async def security_agent(state):
            raise RuntimeError("Unavailable")

        async def quality_agent(state):
            return {"quality_issues": []}

        with patch("app.graph.nodes.SPECIALIST_AGENTS", [security_agent, quality_agent]), \
             patch("app.agents.summary_agent.generate_summary_text", return_value="Partial"):
            report = await run_pr_review(self.pr_url)
        self.assertEqual(report.failed_agents, ["security"])
        self.post.assert_not_called()

    async def test_clean_complete_review_submits_once_with_user_token(self):
        events = [event async for event in stream_pr_review(
            self.pr_url, post_to_github=True, token="fixture",
        )]
        self.post.assert_called_once()
        self.assertEqual(self.post.call_args.kwargs["event"], "APPROVE")
        self.assertEqual(self.post.call_args.kwargs["token"], "fixture")
        self.assertEqual(events[-1]["event"], "complete")
        self.assertEqual(json.loads(events[-1]["data"])["failed_agents"], [])

    async def test_rejected_submission_still_returns_the_report(self):
        self.post.side_effect = RuntimeError("Write access denied")
        events = [event async for event in stream_pr_review(self.pr_url)]
        self.post.assert_called_once()
        report = json.loads(events[-1]["data"])
        self.assertEqual(report["summary"], "Reviewed")
        self.assertEqual(report["github_error"], "Write access denied")

    async def test_stream_serializes_the_same_schema_as_post(self):
        from app.models.response_models import ReviewResponse

        events = [event async for event in stream_pr_review(self.pr_url, post_to_github=False)]
        body = json.loads(events[-1]["data"])
        self.assertEqual(ReviewResponse.model_validate(body).model_dump(mode="json"), body)

    async def test_github_io_runs_outside_the_event_loop_thread(self):
        import threading
        from app.services import review_service

        threads = []

        def fetch(*args, **kwargs):
            threads.append(threading.get_ident())
            return "diff --git a/example.py b/example.py"

        review_service.fetch_pr_diff.side_effect = fetch
        self.post.side_effect = lambda **kwargs: threads.append(threading.get_ident())
        events = [event async for event in stream_pr_review(self.pr_url)]
        self.assertEqual(events[-1]["event"], "complete")
        self.assertEqual(len(threads), 2)
        self.assertNotIn(threading.get_ident(), threads)

    async def test_closing_stream_cancels_unfinished_agents(self):
        import asyncio

        stopped = asyncio.Event()

        async def wait_for_cancel(state):
            try:
                await asyncio.Event().wait()
            finally:
                stopped.set()

        self.agents["quality"].side_effect = wait_for_cancel
        stream = stream_pr_review(self.pr_url)
        async for event in stream:
            if event["event"] == "agent_done":
                break
        await stream.aclose()
        self.assertTrue(stopped.is_set())
        self.post.assert_not_called()

    async def test_incremental_preview_reviews_only_delta_and_never_posts(self):
        from app.services.review_context import ReviewContext

        context = ReviewContext(1, incremental=True)
        with patch("app.services.review_service.read_head", return_value="b" * 40), \
             patch("app.services.review_service.latest_revision", return_value="a" * 40), \
             patch("app.services.review_service.compare_diff", return_value="delta"), \
             patch("app.services.review_context.save_report") as save:
            events = [e async for e in stream_pr_review(self.pr_url, context=context)]
        self.assertEqual(self.agents["security"].await_args.args[0]["diff"], "delta")
        self.assertEqual(json.loads(events[-1]["data"])["baseline_sha"], "a" * 40)
        save.assert_called_once()
        self.post.assert_not_called()

    async def test_truncated_diff_cannot_approve(self):
        from app.core.constants import MAX_DIFF_LENGTH
        from app.services import review_service

        review_service.fetch_pr_diff.return_value = "x" * (MAX_DIFF_LENGTH + 1)
        events = [e async for e in stream_pr_review(self.pr_url)]
        self.assertTrue(json.loads(events[-1]["data"])["truncated"])
        self.post.assert_not_called()

    async def test_unchanged_revision_finishes_without_model_calls(self):
        from app.github.revisions import UnchangedRevision

        with patch("app.services.review_service.load_diff", side_effect=UnchangedRevision("Up to date")):
            events = [e async for e in stream_pr_review(self.pr_url)]
        self.assertEqual(events[-1]["event"], "unchanged")
        for agent in self.agents.values():
            agent.assert_not_awaited()
        self.post.assert_not_called()
