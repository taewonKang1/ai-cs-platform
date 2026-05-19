"""Query rewrite helpers for support RAG."""
from __future__ import annotations

import re
from typing import Iterable


class QueryRewriter:
    """Make masked customer messages more retrievable without exposing raw PII."""

    INTENT_EXPANSIONS = {
        "REFUND_REQUEST": ("refund", "return policy", "refund eligibility"),
        "EXCHANGE_REQUEST": ("exchange", "replacement policy"),
        "ORDER_CANCEL": ("cancel order", "cancellation policy"),
        "DELIVERY_STATUS": ("delivery", "shipping status", "tracking"),
        "DELIVERY_DELAY": ("delivery delay", "late shipment", "compensation"),
        "PAYMENT_ISSUE": ("payment", "billing", "card charge"),
        "COUPON_POINT": ("coupon", "point", "promotion"),
    }
    MASKED_TOKEN_PATTERN = re.compile(r"\{\{[A-Z0-9_]+\}\}|\[[A-Z0-9_]+\]")
    WHITESPACE_PATTERN = re.compile(r"\s+")

    def rewrite(self, query: str, intent: str | None = None) -> str:
        """Return an expanded query for retrieval only."""
        cleaned = self.MASKED_TOKEN_PATTERN.sub(" masked_token ", query)
        cleaned = self.WHITESPACE_PATTERN.sub(" ", cleaned).strip()
        expansions = self._expansions(intent)
        if not expansions:
            return cleaned
        return f"{cleaned} {' '.join(expansions)}".strip()

    def _expansions(self, intent: str | None) -> Iterable[str]:
        if not intent:
            return ()
        return self.INTENT_EXPANSIONS.get(intent.upper(), ())
