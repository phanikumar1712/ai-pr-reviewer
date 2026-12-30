from typing import TypedDict
from typing import List

from app.models.issue import Issue


class PRState(TypedDict):

    pr_url: str

    diff: str

    incremental: bool

    preferences: dict

    parsed_files: list

    security_issues: List[Issue]

    quality_issues: List[Issue]

    performance_issues: List[Issue]

    testing_issues: List[Issue]

    architecture_issues: List[Issue]

    all_issues: List[Issue]

    folder_tree: dict

    failed_agents: List[str]

    final_summary: str
    summary_fallback: bool
