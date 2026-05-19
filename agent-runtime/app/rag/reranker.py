"""Lightweight evidence reranking."""
from datetime import datetime, timezone
from typing import List, Optional

from app.rag.hybrid_search import tokenize
from app.rag.models import RetrievedDocument


class EvidenceReranker:
    """Apply policy-aware boosts after hybrid retrieval."""

    PUBLIC_VISIBILITY = {"customer_public", "public", None}
    INTENT_DOC_TYPE_BOOSTS = {
        "REFUND_REQUEST": {"REFUND_POLICY"},
        "EXCHANGE_REQUEST": {"EXCHANGE_POLICY"},
        "ORDER_CANCEL": {"ORDER_CANCEL_POLICY"},
        "DELIVERY_STATUS": {"SHIPPING_POLICY"},
        "DELIVERY_DELAY": {"SHIPPING_POLICY"},
        "COUPON_POINT": {"COUPON_POLICY", "POINT_POLICY"},
        "PAYMENT_ISSUE": {"PAYMENT_POLICY"},
        "PRIVACY_ISSUE": {"PRIVACY_POLICY"},
        "HUMAN_REQUEST": {"HANDOFF_POLICY"},
    }

    def rerank(
        self,
        documents: List[RetrievedDocument],
        limit: int,
        intent: Optional[str] = None,
        query: Optional[str] = None,
    ) -> List[RetrievedDocument]:
        reranked = sorted(
            documents,
            key=lambda document: self._score(document, intent, query),
            reverse=True,
        )
        for rank, document in enumerate(reranked, start=1):
            document.score = max(0.0, min(1.0, self._score(document, intent, query)))
            if document.lexical_rank is None and document.vector_rank is None:
                document.vector_rank = rank
        return reranked[:limit]

    def _score(
        self,
        document: RetrievedDocument,
        intent: Optional[str] = None,
        query: Optional[str] = None,
    ) -> float:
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

        if self._doc_type_matches_intent(metadata.get("doc_type"), intent):
            score += 0.12

        score += self._query_overlap_boost(document.content, query)
        return score

    def _doc_type_matches_intent(
        self,
        doc_type: Optional[str],
        intent: Optional[str],
    ) -> bool:
        if not doc_type or not intent:
            return False
        return doc_type.upper() in self.INTENT_DOC_TYPE_BOOSTS.get(intent.upper(), set())

    def _query_overlap_boost(self, content: str, query: Optional[str]) -> float:
        if not query:
            return 0.0
        query_terms = set(tokenize(query))
        content_terms = set(tokenize(content))
        if not query_terms or not content_terms:
            return 0.0
        overlap_ratio = len(query_terms & content_terms) / len(query_terms)
        return min(0.08, overlap_ratio * 0.12)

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
