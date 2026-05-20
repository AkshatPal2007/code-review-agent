"""
LangGraph agent state definition.
This TypedDict defines the shared state flowing through every node in the graph.
"""

from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage


class AgentState(TypedDict):
    """Shared state for the code review agent graph."""

    # Input
    input_type: str  # "url" | "snippet" | "file"
    raw_files: list[dict]  # Ingested files: [{filename, content, language}]

    # Model config
    model_provider: str  # "gemini" | "groq"
    model_name: str      # e.g. "gemini-2.5-flash", "llama3-8b-8192"

    # Planning
    review_plan: list[str]  # Ordered filenames from planner

    # Prioritization
    prioritized_files: list[dict]  # Sorted files ready for analysis

    # Analysis
    analysis_results: list[dict]  # Per-file FileReview results
    security_findings: list[dict]  # Security-specific issues
    current_file_index: int  # Loop counter for analyzer

    # Output
    final_report: dict  # Completed ReviewReport

    # LangGraph internals
    messages: Annotated[list[AnyMessage], add_messages]

    # Error handling
    error: str | None
