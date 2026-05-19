"""Lightweight evidence reranking."""
from datetime import datetime, timezone
from typing import List

from app.rag.models import RetrievedDocument


class EvidenceReranker:
    """Apply policy-aware boosts after hybrid retrieval."""

    PUBLIC_VISIBILITY = {"customer_public", "public", None}

    def rerank(self, documents: List[RetrievedDocument], limit: int) -> List[RetrievedDocument]:
        reranked = sorted(
            documents,
            key=lambda document: self._score(document),
            reverse=True,
        )
        for rank, document in enumerate(reranked, start=1):
            document.score = max(0.0, min(1.0, self._score(document)))
            if document.lexical_rank is None and document.vector_rank is None:
                document.vector_rank = rank
        return reranked[:limit]

    def _score(self, document: RetrievedDocument) -> float:
        metadata = document.metadata or {}
        score = document.score

        visibility = metadata.get("visibility")
        if visibility not in self.PUBLIC_VISIBILITY:
            score *= 0.7

        if metadata.get("approved") is False:
            score *= 0.5

        policy_version = str(metadata.get("policy_version") or "")
        if policy_version:
            score += 0.03

        updated_at = metadata.get("updated_at")
        if self._is_recent(updated_at):
            score += 0.03

        return score

    def _is_recent(self, updated_at: object) -> bool:
        if not updated_at:
            return False
        try:
            if isinstance(updated_at, datetime):
                value = updated_at
            else:
                value = datetime.fromisoformat(str(updated_at).replace("Z", "+00:00"))
            age_days = (datetime.now(timezone.utc) - value.astimezone(timezone.utc)).days
            return age_days <= 180
        except Exception:
            return False
