from typing import Annotated

from pydantic import AfterValidator, BaseModel

from app.github.fetch_pr import parse_pr_url


def validate_pr_url(value: str) -> str:
    parse_pr_url(value)
    return value.strip()


PullRequestUrl = Annotated[str, AfterValidator(validate_pr_url)]


class ReviewRequest(BaseModel):
    pr_url: PullRequestUrl
    post_to_github: bool = True
    incremental: bool = False
