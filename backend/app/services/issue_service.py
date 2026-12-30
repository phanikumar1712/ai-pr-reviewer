from app.models.issue import Issue


def merge_issues(security, quality, performance, testing, architecture) -> list[Issue]:
    """Keep specialist order while ignoring exact repeats across scans."""
    unique = {}
    for group in (security, quality, performance, testing, architecture):
        for issue in group:
            unique.setdefault(issue.model_dump_json(), issue)
    return list(unique.values())
