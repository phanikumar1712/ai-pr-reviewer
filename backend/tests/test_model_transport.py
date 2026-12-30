import json
import unittest
from unittest.mock import patch

import httpx
from langchain_openai import ChatOpenAI

from app.services.llm_service import invoke_agent


class TestModelTransport(unittest.IsolatedAsyncioTestCase):
    async def test_client_serializes_only_the_requested_override(self):
        sent = []

        def respond(request):
            sent.append(json.loads(request.content)["model"])
            return httpx.Response(200, json={
                "id": "fixture", "model": sent[-1], "object": "chat.completion",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "[]"},
                             "finish_reason": "stop"}],
            })

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            model = ChatOpenAI(model="fixture/default", api_key="fixture",
                               base_url="https://fixture.invalid/v1", http_async_client=client)
            prefs = {"models": {"testing": "fixture/testing"}}
            with patch("app.services.llm_service.llm", model):
                await invoke_agent("testing", "prompt", prefs)
                await invoke_agent("quality", "prompt", prefs)
        self.assertEqual(sent, ["fixture/testing", "fixture/default"])
