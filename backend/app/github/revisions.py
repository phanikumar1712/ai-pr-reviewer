import re

import requests

from app.github.fetch_pr import parse_pr_url


def pr_api(url):
    pr = parse_pr_url(url)
    return f"https://api.github.com/repos/{pr['owner']}/{pr['repo']}/pulls/{pr['pr_number']}"


def read_head(url, token):
    response = requests.get(pr_api(url), headers={"Authorization": f"Bearer {token}"}, timeout=30)
    response.raise_for_status()
    sha = response.json()["head"]["sha"]
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Invalid pull request revision")
    return sha


class UnchangedRevision(ValueError):
    pass


def compare_diff(url, token, baseline, head):
    """Return None for unreachable/divergent history so the caller can review in full."""
    if baseline == head:
        raise UnchangedRevision("No new commits since the last complete review.")
    repo = pr_api(url).rsplit("/pulls/", 1)[0]
    endpoint = f"{repo}/compare/{baseline}...{head}"
    headers = {"Authorization": f"Bearer {token}"}
    info = requests.get(endpoint, headers=headers, timeout=30)
    if info.status_code in (404, 409, 422):
        return None
    info.raise_for_status()
    if info.json()["status"] != "ahead":
        return None
    diff = requests.get(endpoint, headers={**headers, "Accept": "application/vnd.github.diff"}, timeout=30)
    diff.raise_for_status()
    if not diff.text.strip():
        raise UnchangedRevision("No file changes since the last complete review.")
    return diff.text
