from typing import Dict, List, Literal

from pydantic import BaseModel, Field

from app.models.issue import Issue


class IssueDetail(BaseModel):
    line: int | None = None
    patch: str | None = None
    severity: str
    category: str
    problem: str
    recommendation: str
    code_snippet: str | None = None
    suggestion_snippet: str | None = None


class FileReview(BaseModel):
    path: str
    issue_count: int
    issues: List[IssueDetail]


class ReviewStats(BaseModel):
    total_issues: int
    files_affected: int
    by_severity: Dict[str, int]
    by_category: Dict[str, int]


class RiskAssessment(BaseModel):
    level: Literal["low", "moderate", "high", "unrated"]
    reasons: list[str]


class ReviewResponse(BaseModel):
    summary: str
    stats: ReviewStats
    files_with_issues: List[FileReview]
    folder_tree: Dict
    folder_view: str
    issues: List[Issue]
    failed_agents: list[str] = Field(default_factory=list)
    github_error: str | None = None
    head_sha: str | None = None
    baseline_sha: str | None = None
    source: str = "manual"
    truncated: bool = False
    submitted: bool = False
    history_error: bool = False
    risk: RiskAssessment | None = None
    custom_rules: bool = False
    model_overrides: dict[str, str] = Field(default_factory=dict)
    summary_fallback: bool = False
