"""
Planner Node.
Receives the raw file list and asks Gemini to create an ordered review plan.
Uses PydanticAI for consistency with all other nodes.
"""

import os
import json
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from agent.state import AgentState

load_dotenv()

PLANNER_SYSTEM_PROMPT = """You are an expert code review planner. You will receive a list of files from a code repository.

Your task:
1. Analyze the file list and determine the best ORDER to review them.
2. Prioritize: entry points first (main.py, app.py, index.js), then core logic, then utilities, then tests.
3. Identify and EXCLUDE files that are not worth reviewing (auto-generated, configs with no logic, lock files, etc.)
4. For each file you keep, briefly note what to look for during review.

Return the review plan as structured output."""


class ReviewPlan(BaseModel):
    """Structured output for the planner node."""
    review_order: list[str] = Field(
        description="Ordered list of filenames to review, most important first"
    )
    skip_files: list[str] = Field(
        default_factory=list,
        description="Files to skip (auto-generated, configs, etc.)"
    )
    notes: dict[str, str] = Field(
        default_factory=dict,
        description="Brief note per file on what to look for during review"
    )


from agent.models import get_model

planner_agent = Agent(
    output_type=ReviewPlan,
    system_prompt=PLANNER_SYSTEM_PROMPT,
)


def planner_node(state: AgentState) -> dict:
    """Plan which files to review and in what order."""
    try:
        raw_files = state.get("raw_files", [])
        if not raw_files:
            return {"review_plan": [], "error": "No files to review"}

        # Build file summary for the LLM
        file_summary = []
        for f in raw_files:
            lines = f["content"].count("\n") + 1
            file_summary.append(
                f"- {f['filename']} ({f['language']}, {lines} lines)"
            )

        file_list_str = "\n".join(file_summary)

        result = planner_agent.run_sync(
            f"Here are the files in the repository:\n\n{file_list_str}\n\nCreate a review plan.",
            model=get_model(state)
        )
        plan_data: ReviewPlan = result.output

        review_order = plan_data.review_order

        # Filter to only files we actually have
        available = {f["filename"] for f in raw_files}
        review_plan = [f for f in review_order if f in available]

        # If planner missed some, add them at the end
        for f in raw_files:
            if f["filename"] not in review_plan:
                if f["filename"] not in plan_data.skip_files:
                    review_plan.append(f["filename"])

        return {"review_plan": review_plan}

    except Exception as e:
        error_str = str(e).lower()
        if "429" in error_str or "quota" in error_str or "rate_limit" in error_str:
            raise e

        # Fallback: use files in original order
        fallback = [f["filename"] for f in state.get("raw_files", [])]
        return {
            "review_plan": fallback,
            "error": f"Planner warning (using fallback order): {str(e)}",
        }
