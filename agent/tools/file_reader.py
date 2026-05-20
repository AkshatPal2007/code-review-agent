"""
Local file and snippet reader.
Handles pasted snippets, single file uploads, and directory walks.
"""

import os
import json
from agent.tools.language_detector import detect_language

# Binary file signatures to skip
BINARY_EXTENSIONS = {
    ".pyc", ".pyo", ".exe", ".dll", ".so", ".dylib", ".class",
    ".o", ".obj", ".png", ".jpg", ".jpeg", ".gif", ".ico",
    ".svg", ".woff", ".woff2", ".ttf", ".eot", ".mp4",
    ".mp3", ".zip", ".tar", ".gz", ".pdf",
}

MAX_FILE_SIZE = 100_000  # 100KB


def read_snippet(raw_code: str, filename: str = "snippet.py") -> list[dict]:
    """Wrap a pasted code snippet into the standard file format."""
    language = detect_language(filename)
    return [
        {
            "filename": filename,
            "content": raw_code,
            "language": language,
        }
    ]


def parse_notebook(content: str) -> str:
    """Parse a Jupyter Notebook and extract only the code cells."""
    try:
        nb = json.loads(content)
        code_cells = []
        for cell in nb.get("cells", []):
            if cell.get("cell_type") == "code":
                source = cell.get("source", [])
                if isinstance(source, list):
                    code_cells.append("".join(source))
                else:
                    code_cells.append(source)
        return "\n\n# ---\n\n".join(code_cells)
    except Exception as e:
        return f"# Error parsing notebook: {e}\n\n" + content


def read_file(file_path: str) -> list[dict]:
    """Read a single file from disk."""
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()
    if ext in BINARY_EXTENSIONS:
        raise ValueError(f"Binary file not supported: {file_path}")

    if os.path.getsize(file_path) > MAX_FILE_SIZE:
        raise ValueError(f"File too large (>{MAX_FILE_SIZE} bytes): {file_path}")

    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    return [
        {
            "filename": os.path.basename(file_path),
            "content": content,
            "language": detect_language(file_path),
        }
    ]


def read_directory(dir_path: str, max_files: int = 20) -> list[dict]:
    """Walk a directory and collect all reviewable code files."""
    if not os.path.isdir(dir_path):
        raise NotADirectoryError(f"Not a directory: {dir_path}")

    skip_dirs = {
        "node_modules", "__pycache__", ".git", ".venv", "venv",
        "dist", "build", ".next", ".cache", "coverage",
        ".pytest_cache", "egg-info",
    }

    files = []
    for root, dirs, filenames in os.walk(dir_path):
        # Prune skip directories in-place
        dirs[:] = [d for d in dirs if d not in skip_dirs]

        for fname in filenames:
            if len(files) >= max_files:
                break

            full_path = os.path.join(root, fname)
            ext = os.path.splitext(fname)[1].lower()

            # Skip binaries
            if ext in BINARY_EXTENSIONS:
                continue

            # Skip large files
            try:
                if os.path.getsize(full_path) > MAX_FILE_SIZE:
                    continue
            except OSError:
                continue

            # Only include known code files
            lang = detect_language(fname)
            if lang == "unknown":
                continue

            try:
                with open(full_path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
            except Exception:
                continue

            rel_path = os.path.relpath(full_path, dir_path)
            files.append(
                {
                    "filename": rel_path,
                    "content": content,
                    "language": lang,
                }
            )

    return files
