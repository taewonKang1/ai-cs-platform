"""Build evidence payloads from retrieved documents."""
from typing import Dict, List

from app.rag.models import RetrievedDocument


class CitationBuilder:
    """Create public evidence/citation payloads."""

    def build(self, documents: List[RetrievedDocument]) -> List[Dict]:
        evidence = []
        for index, document in enumerate(documents, start=1):
            metadata = document.metadata or {}
            evidence.append({
                "doc_id": metadata.get("doc_id") or metadata.get("document_id"),
                "chunk_id": metadata.get("chunk_id") or f"chunk_{index}",
                "score": document.score,
                "policy_version": metadata.get("policy_version"),
                "visibility": metadata.get("visibility"),
                "retrieval": {
                    "vector_rank": document.vector_rank,
                    "lexical_rank": document.lexical_rank,
                    "rrf_score": document.rrf_score,
                },
            })
        return evidence

    def build_from_sources(self, sources: List[Dict]) -> List[Dict]:
        """Create evidence payloads from serialized retrieved documents."""
        return [
            {
                "doc_id": source.get("metadata", {}).get("doc_id")
                or source.get("metadata", {}).get("document_id"),
                "chunk_id": source.get("metadata", {}).get("chunk_id")
                or f"chunk_{index + 1}",
                "score": source.get("score", 0.0),
                "policy_version": source.get("metadata", {}).get("policy_version"),
                "visibility": source.get("metadata", {}).get("visibility"),
                "retrieval": {
                    "vector_rank": source.get("vector_rank"),
                    "lexical_rank": source.get("lexical_rank"),
                    "rrf_score": source.get("rrf_score"),
                },
            }
            for index, source in enumerate(sources)
        ]
