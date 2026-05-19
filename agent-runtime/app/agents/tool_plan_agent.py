"""Tool plan agent.

The runtime only proposes tool calls. The Spring Boot Tool Gateway performs the
actual execution and approval checks.
"""
import re
from typing import Dict, List, Optional


class ToolPlanAgent:
    """Build read-only tool plans from intent and masked tokens."""

    ORDER_TOOL_INTENTS = {
        "DELIVERY_STATUS",
        "DELIVERY_DELAY",
        "REFUND_REQUEST",
        "EXCHANGE_REQUEST",
        "ORDER_CANCEL",
    }
    ORDER_TOKEN_PATTERN = re.compile(r"(\{\{ORDER_ID_\d+\}\}|\[ORDER_[A-Z0-9_]+\])")

    async def execute(
        self,
        trace_id: str,
        tenant_id: str,
        masked_message: str,
        triage_result: Dict,
        feature_flags: Dict[str, bool],
    ) -> List[Dict]:
        """Return proposed tools without executing them."""
        if not feature_flags.get("order_read_tool", True):
            return []

        intent = triage_result.get("intent")
        order_token = self._extract_order_token(masked_message)
        should_lookup_order = intent in self.ORDER_TOOL_INTENTS or order_token is not None
        if not should_lookup_order:
            return []

        return [{
            "tool": "order_status_lookup",
            "mode": "READ",
            "args": {
                "order_token": order_token or "{{ORDER_ID_1}}",
            },
            "approval_required": False,
            "policy_guard_required": True,
            "execution_owner": "spring_boot_tool_gateway",
            "idempotency_key": self._idempotency_key(
                trace_id=trace_id,
                tenant_id=tenant_id,
                tool="order_status_lookup",
                arg=order_token or "{{ORDER_ID_1}}",
            ),
        }]

    def _extract_order_token(self, masked_message: str) -> Optional[str]:
        match = self.ORDER_TOKEN_PATTERN.search(masked_message)
        if match:
            return match.group(1)
        return None

    def _idempotency_key(
        self,
        trace_id: str,
        tenant_id: str,
        tool: str,
        arg: str,
    ) -> str:
        return f"{tenant_id}:{trace_id}:{tool}:{arg}"
