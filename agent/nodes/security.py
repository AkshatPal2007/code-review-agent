"""
Security Auditor Node.
Dedicated PydanticAI agent focused exclusively on security vulnerabilities.
Only runs on the top 5 highest-priority files to save API calls.
"""

import os
from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic import BaseModel, Field
from schemas.review import CodeIssue
from agent.state import AgentState
from agent.models import get_model

load_dotenv()

SECURITY_SYSTEM_PROMPT = """You are an elite application security auditor. You will review source code for security vulnerabilities ONLY.

Focus exclusively on:
1. **Hardcoded Secrets**: API keys, passwords, tokens, private keys embedded in code
2. **Injection Attacks**: SQL injection, XSS, command injection, template injection
3. **Insecure Authentication**: Weak password handling, missing rate limiting, session issues
4. **Exposed APIs**: Unprotected endpoints, CORS misconfigurations, missing auth middleware
5. **Insecure Dependencies**: Known vulnerable import patterns
6. **Data Exposure**: PII logging, sensitive data in error messages, debug mode in production
7. **Path Traversal**: Unsanitized file paths, directory traversal vulnerabilities
8. **Insecure Crypto**: Weak hash algorithms (MD5, SHA1 for passwords), hardcoded IVs

For each security issue, set category to "security" and assign severity:
- critical: Immediately exploitable (hardcoded secrets, SQL injection)
- high: Exploitable with some effort (XSS, missing auth)
- medium: Potential risk (weak crypto, verbose errors)
- low: Best practice violation (missing headers, debug logging)

If the code has NO security issues, return an empty list. Do NOT invent false positives."""


class SecurityFindings(BaseModel):
    """Container for security scan results."""
    findings: list[CodeIssue] = Field(
        default_factory=list, description="Security issues found"
    )


security_agent = Agent(
    output_type=SecurityFindings,
    system_prompt=SECURITY_SYSTEM_PROMPT,
)

MAX_SECURITY_FILES = 5


def security_node(state: AgentState) -> dict:
    """Run dedicated security analysis on high-priority files."""
    try:
        prioritized = state.get("prioritized_files", [])
        existing = list(state.get("security_findings", []))

        # Only scan top N files
        files_to_scan = prioritized[:MAX_SECURITY_FILES]

        for file_info in files_to_scan:
            filename = file_info["filename"]
            content = file_info["content"]
            language = file_info["language"]

            prompt = (
                f"Perform a security audit on this file.\n\n"
                f"File: {filename} (Language: {language})\n\n"
                f"```{language.lower()}\n{content}\n```"
            )

            try:
                result = security_agent.run_sync(
                    prompt,
                    model=get_model(state)
                )
                findings: SecurityFindings = result.output

                for issue in findings.findings:
                    # Ensure file field is set correctly
                    issue_dict = issue.model_dump()
                    issue_dict["file"] = filename
                    existing.append(issue_dict)

            except Exception as e:
                error_str = str(e).lower()
                if "429" in error_str or "quota" in error_str or "rate_limit" in error_str:
                    raise e
                try:
                    print(f"⚠️  Security scan failed for {filename}: {e}")
                except UnicodeEncodeError:
                    print(f"Security scan failed for {filename.encode('ascii', 'replace').decode('ascii')}")
                continue

        return {"security_findings": existing}

    except Exception as e:
        error_str = str(e).lower()
        if "429" in error_str or "quota" in error_str or "rate_limit" in error_str:
            raise e
            
        return {
            "security_findings": state.get("security_findings", []),
            "error": f"Security node error: {str(e)}",
        }
