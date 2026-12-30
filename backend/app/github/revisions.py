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
