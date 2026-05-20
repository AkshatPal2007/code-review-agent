"""
Pydantic models for structured code review output.
Uses PydanticAI-compatible models to guarantee schema-valid LLM responses.
"""

from pydantic import BaseModel, Field
from typing import Literal


class CodeIssue(BaseModel):
    """A single issue found during code review."""

    severity: Literal["critical", "high", "medium", "low"] = Field(
        description="How severe the issue is"
    )
    category: Literal["bug", "security", "style", "complexity", "performance"] = Field(
        description="The category this issue falls under"
    )
    file: str = Field(description="The filename where the issue was found")
    line: int | None = Field(
        default=None, description="Approximate line number, if identifiable"
    )
    description: str = Field(description="Clear explanation of the issue")
    suggestion: str = Field(description="Actionable fix or improvement suggestion")


class FileReview(BaseModel):
    """Review results for a single file."""

    filename: str = Field(description="Name of the reviewed file")
    language: str = Field(description="Programming language of the file")
    issues: list[CodeIssue] = Field(
        default_factory=list, description="List of issues found in this file"
    )
    score: int = Field(
        ge=0, le=100, description="Code quality score from 0 to 100"
    )
    summary: str = Field(description="Brief summary of the file's quality")


class ReviewReport(BaseModel):
    """Final aggregated review report across all files."""

    repo_name: str = Field(description="Name of the repository or project reviewed")
    total_files_reviewed: int = Field(description="Number of files analyzed")
    overall_score: int = Field(
        ge=0, le=100, description="Overall code quality score from 0 to 100"
    )
    files: list[FileReview] = Field(
        default_factory=list, description="Per-file review results"
    )
    top_issues: list[CodeIssue] = Field(
        default_factory=list,
        description="Top 5 most critical issues across all files",
    )
    security_summary: str = Field(
        description="Summary of security-related findings"
    )
    recommendations: list[str] = Field(
        default_factory=list,
        description="3-5 actionable recommendations for improving the codebase",
    )
