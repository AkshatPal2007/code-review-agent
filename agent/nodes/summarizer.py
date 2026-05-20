"""
Summarizer Node.
Aggregates all analysis results and security findings into a final ReviewReport.
Uses PydanticAI to generate a coherent summary with recommendations.
"""

import os
import json
import re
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

IMPORTANT: RETURN EXACTLY ONE VALID JSON OBJECT.
Do NOT include markdown formatting (like ```json), preamble, or any extra text. RETURN ONLY RAW JSON."""


summarizer_agent = Agent(
    output_type=str,  # We manually parse to handle strict Groq validation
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

        schema_dict = ReviewReport.model_json_schema()
        schema_json = json.dumps(schema_dict, indent=2)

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
            f"security_summary, and recommendations.\n\n"
            f"EXPECTED JSON SCHEMA:\n"
            f"```json\n{schema_json}\n```\n"
            f"Respond with the raw JSON object matching the schema above and nothing else."
        )

        last_error = None
        for attempt in range(3):
            try:
                print(f"Summarizer Attempt {attempt+1}/3")
                result = summarizer_agent.run_sync(
                    prompt,
                    model=get_model(state)
                )
                raw_output = result.data
                try:
                    print(f"\n--- RAW MODEL OUTPUT ---\n{raw_output}\n------------------------\n")
                except UnicodeEncodeError:
                    safe_output = raw_output.encode("ascii", "replace").decode("ascii")
                    print(f"\n--- RAW MODEL OUTPUT (ASCII) ---\n{safe_output}\n------------------------\n")

                # Robust JSON extraction
                cleaned_output = raw_output.strip()
                match = re.search(r'\{.*\}', cleaned_output, re.DOTALL)
                if match:
                    cleaned_output = match.group(0)

                report = ReviewReport.model_validate_json(cleaned_output)
                report_dict = report.model_dump()
                
                # Re-attach the raw files since we removed them from the schema to reduce nesting
                report_dict["files"] = analysis_results

                return {"final_report": report_dict}
            
            except Exception as e:
                error_str = str(e).lower()
                if "429" in error_str or "quota" in error_str or "rate_limit" in error_str:
                    raise e
                try:
                    print(f"Validation error on attempt {attempt+1}: {e}")
                except UnicodeEncodeError:
                    print(f"Validation error on attempt {attempt+1} (details hidden due to terminal encoding)")
                last_error = e

        raise ValueError(f"validation_failed: Failed to generate valid JSON after 3 attempts.")

    except Exception as e:
        error_str = str(e).lower()
        if "429" in error_str or "quota" in error_str or "rate_limit" in error_str:
            raise e
        if "validation_failed" in error_str:
            raise e  # Let app.py show the structured output failure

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
