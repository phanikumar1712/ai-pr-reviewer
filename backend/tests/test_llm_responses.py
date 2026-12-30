import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.services.llm_service import review_diff


class TestModelResponses(unittest.IsolatedAsyncioTestCase):
    @patch("app.services.llm_service.llm")
    async def test_invalid_output_is_a_failure(self, llm):
        for text in ("invalid JSON", '[{"file":"x.py"}]', "{}"):
            llm.ainvoke = AsyncMock(return_value=SimpleNamespace(content=text))
            with self.subTest(text=text), self.assertRaises(ValueError):
                await review_diff("security", "+x")

    @patch("app.services.llm_service.llm")
    async def test_empty_list_is_a_valid_clean_result(self, llm):
        llm.ainvoke = AsyncMock(return_value=SimpleNamespace(content="[]"))
        self.assertEqual(await review_diff("security", "+x"), [])
