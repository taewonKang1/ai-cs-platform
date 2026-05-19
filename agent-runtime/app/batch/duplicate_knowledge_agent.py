"""Batch agent for duplicate knowledge detection."""
from typing import Dict, List, Tuple

from app.rag.hybrid_search import tokenize


class DuplicateKnowledgeAgent:
    """Detect likely duplicate FAQ/policy documents by token overlap."""

    async def execute(self, documents: List[Dict], threshold: float = 0.82) -> List[Dict]:
        duplicates = []
        for left_index, left in enumerate(documents):
            for right in documents[left_index + 1:]:
                score = self._similarity(left.get("content", ""), right.get("content", ""))
                if score >= threshold:
                    duplicates.append({
                        "left_doc_id": left.get("doc_id") or left.get("docId"),
                        "right_doc_id": right.get("doc_id") or right.get("docId"),
                        "similarity": score,
                        "action": "admin_review",
                    })
        return duplicates

    def _similarity(self, left: str, right: str) -> float:
        left_terms, right_terms = set(tokenize(left)), set(tokenize(right))
        if not left_terms or not right_terms:
            return 0.0
        intersection = len(left_terms & right_terms)
        union = len(left_terms | right_terms)
        return intersection / union
