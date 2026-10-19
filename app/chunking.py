"""Split documents into overlapping word-based chunks."""
from __future__ import annotations


def chunk_text(text: str, chunk_size: int = 120, overlap: int = 20) -> list[str]:
    """Split ``text`` into chunks of about ``chunk_size`` words.

    Consecutive chunks share ``overlap`` words so a sentence cut at a boundary
    still appears whole in at least one chunk.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if not 0 <= overlap < chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size")

    words = text.split()
    if not words:
        return []

    step = chunk_size - overlap
    chunks = []
    for start in range(0, len(words), step):
        piece = words[start:start + chunk_size]
        chunks.append(" ".join(piece))
        if start + chunk_size >= len(words):
            break
    return chunks
