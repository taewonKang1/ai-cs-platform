"""Tool Gateway contract helpers.

Agent Runtime does not execute tools. It only returns tool plans that Spring Boot
can validate through policy guard and execute through the Tool Gateway.
"""
from typing import Dict


class ToolGatewayContract:
    """Convert a tool plan into the Spring Boot gateway request shape."""

    def to_gateway_request(
        self,
        trace_id: str,
        tenant_id: str,
        plan: Dict,
    ) -> Dict:
        return {
            "trace_id": trace_id,
            "tenant_id": tenant_id,
            "tool": plan["tool"],
            "mode": plan["mode"],
            "args": plan.get("args", {}),
            "idempotency_key": plan.get("idempotency_key"),
        }
