"""
Formatting utilities for the Streamlit UI.
Maps review data into display-friendly formats.
"""


def severity_color(severity: str) -> str:
    """Map severity level to a hex color for Streamlit display."""
    colors = {
        "critical": "#FF1744",  # Bright red
        "high": "#FF9100",      # Orange
        "medium": "#FFD600",    # Yellow
        "low": "#448AFF",       # Blue
    }
    return colors.get(severity, "#9E9E9E")


def severity_emoji(severity: str) -> str:
    """Map severity level to an emoji."""
    emojis = {
        "critical": "🔴",
        "high": "🟠",
        "medium": "🟡",
        "low": "🔵",
    }
    return emojis.get(severity, "⚪")


def category_emoji(category: str) -> str:
    """Map issue category to an emoji."""
    emojis = {
        "bug": "🐛",
        "security": "🔒",
        "style": "🎨",
        "complexity": "🧩",
        "performance": "⚡",
    }
    return emojis.get(category, "📋")


def score_to_grade(score: int) -> str:
    """Convert a 0-100 score to a letter grade."""
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"


def score_to_color(score: int) -> str:
    """Map a score to a color for visual display."""
    if score >= 90:
        return "#4CAF50"  # Green
    elif score >= 80:
        return "#8BC34A"  # Light green
    elif score >= 70:
        return "#FFD600"  # Yellow
    elif score >= 60:
        return "#FF9100"  # Orange
    else:
        return "#FF1744"  # Red


def format_issue_card(issue: dict) -> dict:
    """Prepare an issue dict for Streamlit card display."""
    return {
        "severity": issue.get("severity", "low"),
        "severity_color": severity_color(issue.get("severity", "low")),
        "severity_emoji": severity_emoji(issue.get("severity", "low")),
        "category": issue.get("category", "bug"),
        "category_emoji": category_emoji(issue.get("category", "bug")),
        "file": issue.get("file", "unknown"),
        "line": issue.get("line"),
        "description": issue.get("description", ""),
        "suggestion": issue.get("suggestion", ""),
    }


def format_report_summary(report: dict) -> str:
    """Generate a markdown summary string from a ReviewReport dict."""
    score = report.get("overall_score", 0)
    grade = score_to_grade(score)
    total = report.get("total_files_reviewed", 0)
    name = report.get("repo_name", "Unknown")

    lines = [
        f"## 📊 Code Review Report: {name}",
        f"",
        f"**Overall Score:** {score}/100 (Grade: **{grade}**)",
        f"**Files Reviewed:** {total}",
        f"",
    ]

    # Top issues
    top_issues = report.get("top_issues", [])
    if top_issues:
        lines.append("### 🔍 Top Issues")
        for i, issue in enumerate(top_issues, 1):
            sev = severity_emoji(issue.get("severity", "low"))
            cat = category_emoji(issue.get("category", "bug"))
            desc = issue.get("description", "")
            lines.append(f"{i}. {sev} {cat} **{issue.get('file', '')}** — {desc}")
        lines.append("")

    # Security
    sec = report.get("security_summary", "")
    if sec:
        lines.append(f"### 🔒 Security Summary")
        lines.append(sec)
        lines.append("")

    # Recommendations
    recs = report.get("recommendations", [])
    if recs:
        lines.append("### 💡 Recommendations")
        for i, rec in enumerate(recs, 1):
            lines.append(f"{i}. {rec}")

    return "\n".join(lines)
