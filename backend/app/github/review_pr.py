from app.github.github_client import github_post


def create_pr_review(owner, repo, pr_number, body, event="REQUEST_CHANGES",
                     token=None, commit_id=None, comments=None):
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/reviews"
    payload = {"body": body, "event": event}
    if commit_id:
        payload["commit_id"] = commit_id
    if comments:
        payload["comments"] = comments
    return github_post(url, payload, token=token)
