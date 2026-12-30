import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from app.services.llm_service import review_diff


class TestModelResponses(unittest.IsolatedAsyncioTestCase):
    @patch("app.services.llm_service.llm")
    async def test_invalid_output_is_a_failure(self, llm):
        for text in ("invalid JSON", '{"error":"unavailable","issues":[]}', "failure []", '[{"file":"x.py"}]', "{}"):
            llm.ainvoke = AsyncMock(return_value=SimpleNamespace(content=text))
            with self.subTest(text=text), self.assertRaises(ValueError):
                await review_diff("security", "+x")

    @patch("app.services.llm_service.llm")
    async def test_empty_list_is_a_valid_clean_result(self, llm):
        llm.ainvoke = AsyncMock(return_value=SimpleNamespace(content="[]"))
        self.assertEqual(await review_diff("security", "+x"), [])

    def test_fenced_json_preserves_brackets_inside_code(self):
        from app.utils.parser import parse_llm_json_array

        body = '```JSON\n[{"code":"items[0]"}]\n```'
        self.assertEqual(parse_llm_json_array(body), [{"code": "items[0]"}])
