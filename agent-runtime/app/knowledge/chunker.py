"""Text chunking for knowledge indexing."""
from dataclasses import dataclass
from typing import List


@dataclass
class TextChunk:
    """A single indexed text chunk."""

    chunk_id: str
    content: str
    index: int


class TextChunker:
    """Split policy/FAQ text into overlapping chunks."""

    def split(self, text: str, max_chars: int, overlap_chars: int) -> List[TextChunk]:
        normalized = self._normalize(text)
        if not normalized:
            return []

        chunks = []
        start = 0
        chunk_index = 1
        overlap = min(overlap_chars, max_chars // 2)

        while start < len(normalized):
            end = min(start + max_chars, len(normalized))
            end = self._prefer_boundary(normalized, start, end)
            content = normalized[start:end].strip()
            if content:
                chunks.append(TextChunk(
                    chunk_id=f"chunk_{chunk_index:03d}",
                    content=content,
                    index=chunk_index,
                ))
                chunk_index += 1
            if end >= len(normalized):
                break
            start = max(end - overlap, start + 1)

        return chunks

    def _normalize(self, text: str) -> str:
        lines = [line.strip() for line in (text or "").splitlines()]
        return "\n".join(line for line in lines if line)

    def _prefer_boundary(self, text: str, start: int, end: int) -> int:
        if end >= len(text):
            return end
        window = text[start:end]
        for boundary in ("\n\n", "\n", ". ", "? ", "! "):
            index = window.rfind(boundary)
            if index > max(80, len(window) // 2):
                return start + index + len(boundary)
        return end
