"""
GitHub repository fetcher.
Parses a GitHub URL, fetches the file tree, and downloads file contents.
Handles rate limiting with exponential backoff.
"""

import re
import time
import base64
import requests
from typing import Optional


# Files/dirs to skip during ingestion
SKIP_PATTERNS = [
    "node_modules",
    "__pycache__",
    ".git",
    ".venv",
    "venv",
    "dist",
    "build",
    ".next",
    ".cache",
    "coverage",
    ".pytest_cache",
    "egg-info",
]

SKIP_EXTENSIONS = [
    ".lock",
    ".min.js",
    ".min.css",
    ".map",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".ico",
    ".svg",
    ".woff",
    ".woff2",
    ".ttf",
    ".eot",
    ".mp4",
    ".mp3",
    ".zip",
    ".tar",
    ".gz",
    ".pdf",
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".pyc",
    ".pyo",
    ".class",
    ".o",
    ".obj",
]

MAX_FILES = 20
MAX_FILE_SIZE = 100_000  # 100KB per file


def parse_github_url(url: str) -> tuple[str, str]:
    """Extract owner and repo name from a GitHub URL."""
    pattern = r"github\.com/([\w\-\.]+)/([\w\-\.]+)"
    match = re.search(pattern, url)
    if not match:
        raise ValueError(f"Could not parse GitHub URL: {url}")
    owner = match.group(1)
    repo = match.group(2).rstrip("/").removesuffix(".git")
    return owner, repo


def _should_skip(path: str) -> bool:
    """Check if a file path should be skipped."""
    # Skip directories
    for pattern in SKIP_PATTERNS:
        if pattern in path.split("/"):
            return True
    # Skip file extensions
    for ext in SKIP_EXTENSIONS:
        if path.endswith(ext):
            return True
    return False


def _api_request(
    url: str, token: Optional[str] = None, max_retries: int = 3
) -> dict | list:
    """Make a GitHub API request with exponential backoff."""
    headers = {"Accept": "application/vnd.github.v3+json"}
    if token:
        headers["Authorization"] = f"token {token}"

    for attempt in range(max_retries):
        response = requests.get(url, headers=headers, timeout=30)

        if response.status_code == 200:
            return response.json()

        if response.status_code == 429 or response.status_code == 403:
            # Rate limited — exponential backoff
            wait_time = 2 ** (attempt + 1)
            print(f"⏳ Rate limited. Waiting {wait_time}s before retry...")
            time.sleep(wait_time)
            continue

        if response.status_code == 404:
            raise ValueError(
                f"Repository not found or is private. URL: {url}"
            )

        response.raise_for_status()

    raise RuntimeError(f"Failed to fetch {url} after {max_retries} retries")


def fetch_repo_files(
    github_url: str, token: Optional[str] = None
) -> list[dict]:
    """
    Fetch all reviewable files from a GitHub repository.

    Returns a list of dicts: [{"filename": str, "content": str, "language": str}]
    """
    from agent.tools.language_detector import detect_language

    owner, repo = parse_github_url(github_url)

    # Step 1: Get the file tree
    tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/HEAD?recursive=1"
    tree_data = _api_request(tree_url, token)

    if "tree" not in tree_data:
        raise ValueError(f"Could not fetch file tree for {owner}/{repo}")

    # Handle truncated trees (repos with >100,000 entries)
    if tree_data.get("truncated", False):
        print(
            "⚠️  Repository tree is truncated (too many files). "
            "Only a subset of files will be reviewed."
        )

    # Step 2: Filter to reviewable files
    file_paths = []
    for item in tree_data["tree"]:
        if item["type"] != "blob":
            continue
        path = item["path"]
        if _should_skip(path):
            continue
        # Only include files with known code extensions
        lang = detect_language(path)
        if lang != "unknown":
            file_paths.append(path)

    # Step 3: Cap at MAX_FILES
    file_paths = file_paths[:MAX_FILES]

    # Step 4: Fetch file contents
    files = []
    for path in file_paths:
        try:
            content_url = (
                f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"
            )
            file_data = _api_request(content_url, token)

            if file_data.get("size", 0) > MAX_FILE_SIZE:
                print(f"⚠️  Skipping {path} (too large: {file_data['size']} bytes)")
                continue

            # Decode base64 content
            content = base64.b64decode(file_data["content"]).decode(
                "utf-8", errors="replace"
            )

            files.append(
                {
                    "filename": path,
                    "content": content,
                    "language": detect_language(path),
                }
            )
        except Exception as e:
            print(f"⚠️  Could not fetch {path}: {e}")
            continue

    return files
