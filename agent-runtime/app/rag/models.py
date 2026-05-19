"""Shared RAG data structures."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class RetrievedDocument:
    """Normalized retrieved document."""

    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    score: float = 0.0
    distance: float | None = None
    vector_rank: int | None = None
    lexical_rank: int | None = None
    rrf_score: float = 0.0

    @property
    def key(self) -> str:
        doc_id = self.metadata.get("doc_id") or self.metadata.get("document_id")
        chunk_id = self.metadata.get("chunk_id")
        if doc_id or chunk_id:
            return f"{doc_id or 'doc'}::{chunk_id or 'chunk'}"
        return self.content

    def to_dict(self) -> Dict[str, Any]:
        payload = {
            "content": self.content,
            "metadata": self.metadata,
            "score": self.score,
            "rrf_score": self.rrf_score,
        }
        if self.distance is not None:
            payload["distance"] = self.distance
        if self.vector_rank is not None:
            payload["vector_rank"] = self.vector_rank
        if self.lexical_rank is not None:
            payload["lexical_rank"] = self.lexical_rank
        return payload


@dataclass
class RetrievalGrade:
    """CRAG-style retrieval quality grade."""

    label: str
    score: float
    reasons: List[str] = field(default_factory=list)
    corrective_action: str = "none"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "label": self.label,
            "score": self.score,
            "reasons": self.reasons,
            "corrective_action": self.corrective_action,
        }


@dataclass
class RAGContext:
    """Prepared context for answer generation."""

    rewritten_query: str
    documents: List[RetrievedDocument]
    context_text: str
    retrieval_grade: RetrievalGrade

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rewritten_query": self.rewritten_query,
            "documents": [document.to_dict() for document in self.documents],
            "context_text": self.context_text,
            "retrieval_grade": self.retrieval_grade.to_dict(),
        }
