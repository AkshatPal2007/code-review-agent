"""
Token-aware file chunker.
Splits large files into overlapping chunks that fit within LLM context limits.
"""

import tiktoken


def count_tokens(text: str, model: str = "cl100k_base") -> int:
    """
    Count tokens in a string using tiktoken.

    Note: tiktoken uses OpenAI tokenizers. For Gemini, this is an approximation
    but close enough for chunking purposes. A rough rule: 1 token ≈ 4 chars.
    """
    try:
        encoding = tiktoken.get_encoding(model)
        return len(encoding.encode(text))
    except Exception:
        # Fallback: rough character-based estimate
        return len(text) // 4


def chunk_file(
    content: str,
    max_tokens: int = 3000,
    overlap_tokens: int = 200,
) -> list[dict]:
    """
    Split file content into overlapping chunks if it exceeds max_tokens.

    Args:
        content: The full file content as a string.
        max_tokens: Maximum tokens per chunk.
        overlap_tokens: Number of overlapping tokens between chunks.

    Returns:
        List of dicts: [{chunk_index, total_chunks, content}]
    """
    total_tokens = count_tokens(content)

    # If the file fits in one chunk, return as-is
    if total_tokens <= max_tokens:
        return [
            {
                "chunk_index": 0,
                "total_chunks": 1,
                "content": content,
            }
        ]

    # Split by lines to avoid breaking mid-line
    lines = content.split("\n")
    chunks = []
    current_chunk_lines = []
    current_tokens = 0

    for line in lines:
        line_tokens = count_tokens(line)
        if current_tokens + line_tokens > max_tokens and current_chunk_lines:
            # Save current chunk
            chunks.append("\n".join(current_chunk_lines))

            # Keep overlap: take the last N lines that fit within overlap_tokens
            overlap_lines = []
            overlap_count = 0
            for prev_line in reversed(current_chunk_lines):
                prev_tokens = count_tokens(prev_line)
                if overlap_count + prev_tokens > overlap_tokens:
                    break
                overlap_lines.insert(0, prev_line)
                overlap_count += prev_tokens

            current_chunk_lines = overlap_lines
            current_tokens = overlap_count

        current_chunk_lines.append(line)
        current_tokens += line_tokens

    # Don't forget the last chunk
    if current_chunk_lines:
        chunks.append("\n".join(current_chunk_lines))

    return [
        {
            "chunk_index": i,
            "total_chunks": len(chunks),
            "content": chunk,
        }
        for i, chunk in enumerate(chunks)
    ]
