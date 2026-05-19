"""Build compact RAG context for LLM prompts."""
from typing import List

from app.rag.models import RetrievedDocument


class ContextBuilder:
    """Build citation-marked context from validated documents."""

    def __init__(self, max_chars: int = 6000):
        self.max_chars = max_chars

    def build(self, documents: List[RetrievedDocument]) -> str:
        parts = []
        remaining = self.max_chars

        for index, document in enumerate(documents, start=1):
            if remaining <= 0:
                break
            citation = self._citation_label(document, index)
            content = document.content.strip()
            if not content:
                continue
            block = f"[{citation}]\n{content}\n"
            if len(block) > remaining:
                block = block[:remaining]
            parts.append(block)
            remaining -= len(block)

        return "\n".join(parts).strip()

    def _citation_label(self, document: RetrievedDocument, index: int) -> str:
        metadata = document.metadata or {}
        doc_id = metadata.get("doc_id") or metadata.get("document_id") or f"doc_{index}"
        chunk_id = metadata.get("chunk_id") or f"chunk_{index}"
        return f"{doc_id}:{chunk_id}"
