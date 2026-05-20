"""
Input configuration schema with validation.
"""

import re
from pydantic import BaseModel, Field, field_validator
from typing import Literal


class InputConfig(BaseModel):
    """Configuration for how code is provided to the agent."""

    input_type: Literal["url", "snippet", "file"] = Field(
        description="How the code is being provided"
    )
    source: str = Field(
        description="The GitHub URL, raw code snippet, or file/directory path"
    )
    github_token: str | None = Field(
        default=None,
        description="Optional GitHub personal access token for higher rate limits",
    )

    @field_validator("source")
    @classmethod
    def validate_source(cls, v: str, info) -> str:
        """Validate GitHub URL format when input_type is 'url'."""
        if info.data.get("input_type") == "url":
            pattern = r"^https://github\.com/[\w\-\.]+/[\w\-\.]+/?.*$"
            if not re.match(pattern, v):
                raise ValueError(
                    f"Invalid GitHub URL: {v}. "
                    "Expected format: https://github.com/owner/repo"
                )
        return v
