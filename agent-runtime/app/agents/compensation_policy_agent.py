"""Compensation policy agent."""
from typing import Dict

from app.llm.structured_schemas import COMPENSATION_SCHEMA


class CompensationPolicyAgent:
    """Recommend compensation review without performing a write action."""

    COMPENSATION_INTENTS = {"DELIVERY_DELAY", "STRONG_COMPLAINT", "COMPLAINT"}

    def __init__(self, llm_client=None):
        self.llm_client = llm_client

    async def execute(
        self,
        triage_result: Dict,
        tenant_policy_summary: Dict,
    ) -> Dict:
        """Return a policy-bound compensation recommendation."""
        if self.llm_client and hasattr(self.llm_client, "generate_json"):
            try:
                return await self._llm_recommendation(
                    triage_result,
                    tenant_policy_summary,
                )
            except Exception:
                pass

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

    async def _llm_recommendation(
        self,
        triage_result: Dict,
        tenant_policy_summary: Dict,
    ) -> Dict:
        prompt = f"""
Recommend whether this customer-support case should be flagged for compensation
review. Do not approve or execute compensation. Return only policy-bound
recommendation data.

Triage:
{triage_result}

Tenant policy:
{tenant_policy_summary}
"""
        return await self.llm_client.generate_json(
            prompt=prompt,
            schema_name="compensation_policy_result",
            schema=COMPENSATION_SCHEMA,
            temperature=0.1,
            max_tokens=500,
            model_tier="premium_reasoning",
        )
