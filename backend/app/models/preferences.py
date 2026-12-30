from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Agent = Literal["security", "quality", "performance", "testing", "architecture", "summary"]


class Preferences(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    rules: str = Field(default="", max_length=2000)
    models: dict[Agent, str] = Field(default_factory=dict)
