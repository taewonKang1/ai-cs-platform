"""Batch agent that converts knowledge gaps into FAQ candidates."""
from typing import Dict, List


class FAQCandidateAgent:
    """Create review-only FAQ candidates from unanswered questions."""

    async def execute(self, gaps: List[Dict]) -> List[Dict]:
        candidates = []
        for gap in gaps:
            question = gap.get("question") or gap.get("message") or ""
            if not question:
                continue
            candidates.append({
                "question": question,
                "draft_answer": "TBD - requires admin review and approved source.",
                "source": "knowledge_gap",
                "confidence": min(0.8, float(gap.get("confidence", 0.6))),
                "approval_required": True,
                "metadata": {
                    "conversation_id": gap.get("conversation_id"),
                    "gap_type": gap.get("gap_type", "unanswered_question"),
                    "priority": gap.get("priority", "medium"),
                },
            })
        return candidates
