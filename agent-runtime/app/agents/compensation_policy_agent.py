"""Compensation policy agent."""
from typing import Dict


class CompensationPolicyAgent:
    """Recommend compensation review without performing a write action."""

    COMPENSATION_INTENTS = {"DELIVERY_DELAY", "STRONG_COMPLAINT", "COMPLAINT"}

    async def execute(
        self,
        triage_result: Dict,
        tenant_policy_summary: Dict,
    ) -> Dict:
        """Return a policy-bound compensation recommendation."""
        intent = triage_result.get("intent")
        decision = triage_result.get("decision", {})
        enabled = bool(tenant_policy_summary.get("compensation_enabled", False))
        requested = bool(decision.get("compensation_check_required", False))
        recommended = enabled and (requested or intent in self.COMPENSATION_INTENTS)
        max_auto_point = int(tenant_policy_summary.get("max_auto_point") or 0)

        return {
            "compensation_recommended": recommended,
            "recommended_type": "POINT" if recommended else None,
            "recommended_amount": min(max_auto_point, 3000) if recommended else 0,
            "approval_required": recommended,
            "reason": (
                "Policy review candidate only; backend approval must decide payout."
                if recommended
                else "Compensation was not recommended by policy conditions."
            ),
        }
