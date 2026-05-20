"""
Prioritizer Node.
Pure deterministic Python logic — no LLM calls.
Sorts files by importance: entry points first, then core logic, then utils, then tests.
"""

from agent.state import AgentState

# Entry point filenames (highest priority)
ENTRY_POINTS = {
    "main.py", "app.py", "index.js", "index.ts", "server.py",
    "server.js", "server.ts", "manage.py", "wsgi.py", "asgi.py",
    "main.go", "main.rs", "Main.java", "Program.cs",
    "index.jsx", "index.tsx", "App.jsx", "App.tsx",
}

# Test-related patterns (lowest priority)
TEST_PATTERNS = ["test_", "_test.", ".test.", ".spec.", "tests/", "test/", "__tests__"]

# Config/data files (low priority)
CONFIG_PATTERNS = [".json", ".yaml", ".yml", ".toml", ".xml", ".env", ".cfg", ".ini"]

# High-value languages (boost priority)
HIGH_VALUE_LANGUAGES = {"Python", "JavaScript", "TypeScript", "Java", "Go", "Rust", "C#"}


def _priority_score(file_info: dict) -> int:
    """
    Compute a priority score for a file. Lower = higher priority.

    Scoring:
      0-9:   Entry points
      10-19: Core logic in high-value languages
      20-29: Core logic in other languages
      30-39: Utility/helper files
      40-49: Config files
      50-59: Test files
    """
    filename = file_info["filename"]
    language = file_info.get("language", "unknown")
    basename = filename.split("/")[-1]

    # Entry points
    if basename in ENTRY_POINTS:
        return 0

    # Test files
    for pattern in TEST_PATTERNS:
        if pattern in filename.lower():
            return 50

    # Config files
    for pattern in CONFIG_PATTERNS:
        if filename.endswith(pattern):
            return 40

    # Core logic files in high-value languages
    if language in HIGH_VALUE_LANGUAGES:
        return 10

    # Everything else
    return 20


def prioritizer_node(state: AgentState) -> dict:
    """Sort files by review priority — no LLM call needed."""
    raw_files = state.get("raw_files", [])
    review_plan = state.get("review_plan", [])

    # Build a lookup for quick access
    file_lookup = {f["filename"]: f for f in raw_files}

    # Use the planner's order as a tiebreaker
    plan_order = {name: idx for idx, name in enumerate(review_plan)}

    # Sort: primary by priority score, secondary by planner order
    sorted_files = sorted(
        raw_files,
        key=lambda f: (
            _priority_score(f),
            plan_order.get(f["filename"], 999),
        ),
    )

    return {"prioritized_files": sorted_files, "current_file_index": 0}
