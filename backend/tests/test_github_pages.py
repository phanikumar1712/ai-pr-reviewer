import unittest
from unittest.mock import patch

import httpx

from app.services.github_oauth_service import count_open_prs, list_user_repos


class TestGitHubPages(unittest.IsolatedAsyncioTestCase):
    @patch("httpx.AsyncClient.get")
    async def test_failed_counts_do_not_look_like_zero_open_prs(self, get):
        request = httpx.Request("GET", "https://api.github.com/search/issues")
        get.return_value = httpx.Response(503, request=request)
        with self.assertRaises(httpx.HTTPStatusError):
            await count_open_prs("fixture", "a/b")

    @patch("httpx.AsyncClient.get")
    async def test_pagination_uses_link_header_even_on_full_last_page(self, get):
        request = httpx.Request("GET", "https://api.github.com/user/repos")
        for rel in ("next", "prev"):
            get.return_value = httpx.Response(200, json=[{}], request=request,
                headers={"Link": f'<https://api.github.com/user/repos?page=2>; rel="{rel}"'})
            _, has_next = await list_user_repos("fixture", per_page=1)
            self.assertEqual(has_next, rel == "next")
