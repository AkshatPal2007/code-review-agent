"""
Summarizer Node.
Aggregates all analysis results and security findings into a final ReviewReport.
Uses PydanticAI to generate a coherent summary with recommendations.
"""

import os
import json
from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from schemas.review import ReviewReport
from agent.state import AgentState
from agent.models import get_model

load_dotenv()

SUMMARIZER_SYSTEM_PROMPT = """You are a senior engineering lead writing the final code review report.

You will receive:
1. Per-file analysis results (issues, scores, summaries)
2. Security-specific findings

Your task:
1. Compute an overall_score as a weighted average of file scores (weight critical-issue files lower)
2. Select the top 5 most critical issues across ALL files (deduplicate similar issues)
3. Write a clear security_summary paragraph
4. Generate 3-5 actionable, specific recommendations for the team
5. Set repo_name and total_files_reviewed from the data

Be concise, professional, and actionable. Avoid generic advice — reference specific files and issues."""


summarizer_agent = Agent(
    output_type=ReviewReport,
    system_prompt=SUMMARIZER_SYSTEM_PROMPT,
)


def summarizer_node(state: AgentState) -> dict:
    """Aggregate all results into a final ReviewReport."""
    try:
        analysis_results = state.get("analysis_results", [])
        security_findings = state.get("security_findings", [])
        input_type = state.get("input_type", "unknown")

        # Determine repo name
        raw_files = state.get("raw_files", [])
        if raw_files:
            first_file = raw_files[0]["filename"]
            # Try to extract repo name from path
            parts = first_file.split("/")
            repo_name = parts[0] if len(parts) > 1 else "Code Review"
        else:
            repo_name = "Code Review"

        # Build context for the summarizer
        context = {
            "repo_name": repo_name,
            "total_files": len(analysis_results),
            "file_reviews": analysis_results,
            "security_findings": security_findings,
        }

        prompt = (
            f"Generate the final code review report.\n\n"
            f"**Input type:** {input_type}\n"
            f"**Repo/Project name:** {repo_name}\n"
            f"**Total files reviewed:** {len(analysis_results)}\n\n"
            f"### Per-File Analysis Results:\n"
            f"```json\n{json.dumps(analysis_results, indent=2)[:8000]}\n```\n\n"
            f"### Security Findings:\n"
            f"```json\n{json.dumps(security_findings, indent=2)[:4000]}\n```\n\n"
            f"Generate the final ReviewReport with overall_score, top_issues, "
            f"security_summary, and recommendations."
        )

        result = summarizer_agent.run_sync(
            prompt,
            model=get_model(state)
        )
        report: ReviewReport = result.output

        return {"final_report": report.model_dump()}

    except Exception as e:
        error_str = str(e).lower()
        if "429" in error_str or "quota" in error_str or "rate_limit" in error_str:
            raise e

        # Fallback: build a basic report from raw data
        analysis_results = state.get("analysis_results", [])
        scores = [r.get("score", 50) for r in analysis_results]
        avg = sum(scores) // len(scores) if scores else 50

        fallback_report = {
            "repo_name": "Code Review",
            "total_files_reviewed": len(analysis_results),
            "overall_score": avg,
            "files": analysis_results,
            "top_issues": [],
            "security_summary": f"Summarizer encountered an error: {str(e)}",
            "recommendations": [
                "Review the individual file reports for detailed findings."
            ],
        }

        return {
            "final_report": fallback_report,
            "error": f"Summarizer error (using fallback): {str(e)}",
        }
