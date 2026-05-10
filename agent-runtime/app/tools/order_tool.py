"""
Tool for order inquiries
"""
from typing import Dict


class OrderTool:
    """Tool for querying order information"""

    def __init__(self):
        # In production, connect to actual order API
        pass

    async def query_order(self, order_id: str) -> Dict:
        """Query order status"""
        # Mock implementation
        return {
            "order_id": order_id,
            "status": "SHIPPED",
            "tracking_number": "TRACK123",
            "estimated_delivery": "2024-01-15",
        }

    async def check_refund_eligibility(self, order_id: str) -> Dict:
        """Check if order is eligible for refund"""
        # Mock implementation
        return {
            "order_id": order_id,
            "eligible": True,
            "reason": "Within return window",
        }