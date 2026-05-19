"""CRAG-style retrieval quality grading."""
from typing import List

from app.rag.models import RetrievalGrade, RetrievedDocument


class RetrievalGrader:
    """Assess whether retrieved evidence is good enough for generation."""

    def grade(self, documents: List[RetrievedDocument]) -> RetrievalGrade:
        if not documents:
            return RetrievalGrade(
                label="incorrect",
                score=0.0,
                reasons=["no_documents"],
                corrective_action="handoff",
            )

        top_score = max(document.score for document in documents)
        public_count = sum(1 for document in documents if self._is_customer_visible(document))
        source_count = len(documents)
        reasons = []

        if public_count == 0:
            reasons.append("no_customer_visible_sources")
        if top_score < 0.35:
            reasons.append("low_top_score")
        if source_count < 2:
            reasons.append("single_source")

        if public_count > 0 and top_score >= 0.55:
            return RetrievalGrade(
                label="correct",
                score=top_score,
                reasons=reasons,
                corrective_action="generate",
            )
        if public_count > 0 and top_score >= 0.30:
            return RetrievalGrade(
                label="ambiguous",
                score=top_score,
                reasons=reasons or ["ambiguous_evidence"],
                corrective_action="generate_with_caution",
            )
        return RetrievalGrade(
            label="incorrect",
            score=top_score,
            reasons=reasons or ["insufficient_evidence"],
            corrective_action="handoff",
        )

    def _is_customer_visible(self, document: RetrievedDocument) -> bool:
        visibility = (document.metadata or {}).get("visibility")
        return visibility in {"customer_public", "public", None}
