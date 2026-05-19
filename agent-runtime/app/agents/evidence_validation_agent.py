"""Evidence validation agent for grounded customer replies."""
from typing import Dict, List, Optional

from app.schemas.agent import EvidenceValidationResult


class EvidenceValidationAgent:
    """Validate whether a RAG answer is grounded enough to send."""

    BLOCKED_PHRASES = (
        "무조건 환불",
        "반드시 보상",
        "100% 환불",
        "책임지겠습니다",
        "확실히 처리",
    )
    HIGH_RISK_INTENTS = {"LEGAL_RISK", "PRIVACY_ISSUE", "STRONG_COMPLAINT"}

    async def execute(
        self,
        triage_result: Dict,
        rag_result: Optional[Dict],
    ) -> Dict:
        """Return grounding and handoff decisions."""
        issues: List[Dict] = []
        decision = triage_result.get("decision", {})
        intent = triage_result.get("intent", "UNKNOWN")
        risk_level = self._risk_level(triage_result)
        answer = (rag_result or {}).get("answer", "")
        sources = (rag_result or {}).get("sources") or []
        grounding_score = float((rag_result or {}).get("evidence_score") or 0.0)
        retrieval_grade = (rag_result or {}).get("retrieval_grade") or {}
        retrieval_label = retrieval_grade.get("label")

        if intent in self.HIGH_RISK_INTENTS or risk_level == "HIGH":
            issues.append({
                "code": "high_risk_requires_handoff",
                "severity": "blocker",
            })

        if decision.get("rag_required", False) and not sources:
            issues.append({"code": "no_evidence", "severity": "blocker"})

        if retrieval_label in {"incorrect", "unavailable"}:
            issues.append({"code": "retrieval_grade_incorrect", "severity": "blocker"})
        elif retrieval_label == "ambiguous":
            issues.append({"code": "retrieval_grade_ambiguous", "severity": "warning"})

        if sources and grounding_score < 0.35:
            issues.append({"code": "low_grounding_score", "severity": "blocker"})

        if "human review is required" in answer.lower():
            issues.append({"code": "generation_failed_or_deferred", "severity": "blocker"})

        blocked_phrase = self._blocked_phrase(answer)
        if blocked_phrase:
            issues.append({
                "code": "overcommitted_policy_language",
                "severity": "blocker",
                "phrase": blocked_phrase,
            })

        has_blocker = any(issue.get("severity") == "blocker" for issue in issues)
        answer_allowed = bool(decision.get("answer_allowed", True)) and not has_blocker
        handoff_required = bool(decision.get("handoff_required", False)) or has_blocker

        return EvidenceValidationResult(
            grounding_score=grounding_score,
            answer_allowed=answer_allowed,
            handoff_required=handoff_required,
            issues=issues,
        ).model_dump()

    def _risk_level(self, triage_result: Dict) -> str:
        risk = triage_result.get("risk") or {}
        return str(risk.get("level") or "MEDIUM").upper()

    def _blocked_phrase(self, answer: str) -> Optional[str]:
        for phrase in self.BLOCKED_PHRASES:
            if phrase in answer:
                return phrase
        return None
