"""
Analyzer Node.
Uses PydanticAI Agent with result_type=FileReview to perform structured code review.
Processes one file per invocation and uses the chunker for large files.
"""

import os
from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from schemas.review import FileReview, CodeIssue
from utils.chunker import chunk_file, count_tokens
from agent.state import AgentState

load_dotenv()

ANALYZER_SYSTEM_PROMPT = """You are an expert code reviewer. You will review a single source code file and produce a structured review.

Focus on:
1. **Bugs**: Logic errors, off-by-one errors, null/undefined handling, race conditions
2. **Complexity**: Functions that are too long, deep nesting, high cyclomatic complexity
3. **Dead Code**: Unused variables, unreachable code, commented-out blocks
4. **Error Handling**: Missing try/catch, unhandled promises, bare except clauses
5. **Performance**: Unnecessary loops, N+1 queries, memory leaks, blocking I/O
6. **Style**: Naming conventions, inconsistent formatting, missing docstrings

For each issue found, provide:
- severity: critical, high, medium, or low
- category: bug, security, style, complexity, or performance
- file: the filename
- line: approximate line number (best guess)
- description: clear explanation
- suggestion: actionable fix

Also provide:
- score: 0-100 code quality score (100 = perfect, 0 = terrible)
- summary: 1-2 sentence summary of the file's quality

Be thorough but fair. Don't invent issues that don't exist. If the code is good, say so."""


# Initialize PydanticAI agent with Gemini
# GoogleModel reads GEMINI_API_KEY from environment automatically
model = GoogleModel("gemini-2.5-flash")

analyzer_agent = Agent(
    model=model,
    output_type=FileReview,
    system_prompt=ANALYZER_SYSTEM_PROMPT,
)


def analyzer_node(state: AgentState) -> dict:
    """Analyze the current file and append results."""
    try:
        prioritized = state.get("prioritized_files", [])
        idx = state.get("current_file_index", 0)
        results = list(state.get("analysis_results", []))

        if idx >= len(prioritized):
            return {"analysis_results": results}

        file_info = prioritized[idx]
        filename = file_info["filename"]
        content = file_info["content"]
        language = file_info["language"]

        # Check if file needs chunking
        token_count = count_tokens(content)

        if token_count > 3000:
            # Chunk and analyze each chunk, then merge
            chunks = chunk_file(content)
            all_issues: list[dict] = []
            scores: list[int] = []

            for chunk in chunks:
                chunk_prompt = (
                    f"File: {filename} (Language: {language})\n"
                    f"Chunk {chunk['chunk_index'] + 1}/{chunk['total_chunks']}\n\n"
                    f"```{language.lower()}\n{chunk['content']}\n```"
                )
                result = analyzer_agent.run_sync(chunk_prompt)
                review: FileReview = result.output
                all_issues.extend([issue.model_dump() for issue in review.issues])
                scores.append(review.score)

            # Merge chunk results
            avg_score = sum(scores) // len(scores) if scores else 50
            merged = FileReview(
                filename=filename,
                language=language,
                issues=[CodeIssue(**i) for i in all_issues],
                score=avg_score,
                summary=f"File analyzed in {len(chunks)} chunks. Average score: {avg_score}/100.",
            )
        else:
            # Single-shot analysis
            prompt = (
                f"File: {filename} (Language: {language})\n\n"
                f"```{language.lower()}\n{content}\n```"
            )
            result = analyzer_agent.run_sync(prompt)
            merged = result.output

        results.append(merged.model_dump())

        return {
            "analysis_results": results,
            "current_file_index": idx + 1,
        }

    except Exception as e:
        idx = state.get("current_file_index", 0)
        prioritized = state.get("prioritized_files", [])
        fname = prioritized[idx]["filename"] if idx < len(prioritized) else "unknown"
        results = list(state.get("analysis_results", []))

        # Add a fallback review for the failed file
        fallback = FileReview(
            filename=fname,
            language="unknown",
            issues=[],
            score=50,
            summary=f"Analysis failed: {str(e)}",
        )
        results.append(fallback.model_dump())

        return {
            "analysis_results": results,
            "current_file_index": idx + 1,
            "error": f"Analyzer error on {fname}: {str(e)}",
        }
