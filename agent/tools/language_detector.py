"""
Language detector based on file extensions.
Maps common file extensions to human-readable language names.
"""

import os

EXTENSION_MAP: dict[str, str] = {
    # Python
    ".py": "Python",
    ".pyw": "Python",
    ".pyi": "Python",
    # JavaScript
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".jsx": "JavaScript (React)",
    # TypeScript
    ".ts": "TypeScript",
    ".tsx": "TypeScript (React)",
    # Web
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".sass": "SASS",
    ".less": "LESS",
    # Java
    ".java": "Java",
    # Kotlin
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    # Go
    ".go": "Go",
    # Rust
    ".rs": "Rust",
    # C / C++
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".hh": "C++",
    # C#
    ".cs": "C#",
    # Ruby
    ".rb": "Ruby",
    ".erb": "Ruby (ERB)",
    # PHP
    ".php": "PHP",
    # Shell
    ".sh": "Shell",
    ".bash": "Shell",
    ".zsh": "Shell",
    ".fish": "Shell",
    # Swift
    ".swift": "Swift",
    # Dart
    ".dart": "Dart",
    # Scala
    ".scala": "Scala",
    # R
    ".r": "R",
    ".R": "R",
    # Lua
    ".lua": "Lua",
    # Perl
    ".pl": "Perl",
    ".pm": "Perl",
    # SQL
    ".sql": "SQL",
    # Config / Data (reviewable)
    ".json": "JSON",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".toml": "TOML",
    ".xml": "XML",
    # Markdown (reviewable for docs)
    ".md": "Markdown",
    # Docker
    ".dockerfile": "Dockerfile",
    # Makefile
    ".makefile": "Makefile",
    ".mk": "Makefile",
}

# Special filenames without extensions
FILENAME_MAP: dict[str, str] = {
    "Dockerfile": "Dockerfile",
    "Makefile": "Makefile",
    "Gemfile": "Ruby",
    "Rakefile": "Ruby",
    "Procfile": "Procfile",
    "Vagrantfile": "Ruby",
}


def detect_language(filepath: str) -> str:
    """
    Detect the programming language of a file from its extension or name.

    Args:
        filepath: The file path or filename.

    Returns:
        The language name, or 'unknown' if not recognized.
    """
    basename = os.path.basename(filepath)

    # Check special filenames first
    if basename in FILENAME_MAP:
        return FILENAME_MAP[basename]

    ext = os.path.splitext(basename)[1].lower()
    return EXTENSION_MAP.get(ext, "unknown")
