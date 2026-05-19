"""Handoff summary agent."""
from typing import Dict, List

from app.schemas.agent import HandoffSummaryResult


class HandoffSummaryAgent:
    """Create a compact summary for human support agents."""

    async def execute(
        self,
        masked_message: str,
        triage_result: Dict,
        validation_result: Dict,
        tool_plan: List[Dict],
    ) -> Dict:
        """Build a deterministic handoff summary from runtime state."""
        intent = triage_result.get("intent", "UNKNOWN")
        risk_level = self._risk_level(triage_result)
        emotion_level = self._emotion_level(triage_result)
        issues = validation_result.get("issues", [])
        issue_codes = [issue.get("code", "unknown") for issue in issues]
        previous_actions = ["triage_completed"]

        if validation_result.get("grounding_score", 0) > 0:
            previous_actions.append("rag_evidence_checked")
        if tool_plan:
            previous_actions.append("tool_plan_prepared")

        summary = (
            f"Masked customer message needs human review. "
            f"Intent={intent}, risk={risk_level}, issues={','.join(issue_codes) or 'none'}."
        )

        return HandoffSummaryResult(
            summary=summary,
            intent=intent,
            risk_level=risk_level,
            emotion_level=emotion_level,
            previous_actions=previous_actions,
            recommended_action=self._recommended_action(intent, masked_message),
        ).model_dump(by_alias=True)

    def _risk_level(self, triage_result: Dict) -> str:
        risk = triage_result.get("risk") or {}
        return str(risk.get("level") or "MEDIUM").upper()

    def _emotion_level(self, triage_result: Dict) -> str:
        emotion = triage_result.get("emotion") or {}
        return str(emotion.get("level") or "UNKNOWN").upper()

    def _recommended_action(self, intent: str, masked_message: str) -> str:
        if intent in {"REFUND_REQUEST", "EXCHANGE_REQUEST", "ORDER_CANCEL"}:
            return "Check order status and approved policy before promising any action."
        if intent in {"LEGAL_RISK", "PRIVACY_ISSUE", "STRONG_COMPLAINT"}:
            return "Escalate to a senior agent and keep the response policy-bound."
        if "{{ORDER_ID_" in masked_message or "[ORDER_" in masked_message:
            return "Use the order lookup tool through the Tool Gateway."
        return "Review customer context and answer with approved knowledge only."
