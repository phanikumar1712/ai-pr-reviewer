from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from evaluation.dataset import load_cases
from evaluation.runner import live_records


class SpecialistIntegrationTests(IsolatedAsyncioTestCase):
    async def test_real_prompts_receive_only_the_change_and_use_the_selected_model(self):
        case = next(c for c in load_cases() if c.id == "session-log-bug")
        fake = AsyncMock(return_value=SimpleNamespace(content="[]"))
        with patch("app.core.config.OPENROUTER_API_KEY", "mock-key"), \
             patch("app.core.config.REVIEW_MODELS", ("mock-model",)), \
             patch("app.services.llm_service.llm", SimpleNamespace(ainvoke=fake)):
            rows = [row async for row in live_records([case], "mock-model")]
        self.assertEqual(rows[0]["failed_agents"], [])
        self.assertEqual(fake.await_count, 5)
        for call in fake.await_args_list:
            self.assertEqual(call.kwargs["model"], "mock-model")
            prompt = call.args[0]
            self.assertIn(case.diff, prompt)
            self.assertNotIn(case.id, prompt)
            self.assertNotIn(case.expected[0].reason, prompt)
