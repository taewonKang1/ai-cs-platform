"""Batch agent for extracting learning signals from conversations."""
from typing import Dict, List


class ConversationLearningAgent:
    """Extract safe learning events without auto-publishing knowledge."""

    async def execute(self, conversations: List[Dict]) -> List[Dict]:
        events = []
        for conversation in conversations:
            if conversation.get("handoff_required") or conversation.get("ai_failed"):
                events.append({
                    "conversation_id": conversation.get("id"),
                    "event_type": "learning_candidate",
                    "question": conversation.get("message"),
                    "reason": self._reason(conversation),
                    "approval_required": True,
                })
        return events

    def _reason(self, conversation: Dict) -> str:
        if conversation.get("ai_failed"):
            return "ai_failed"
        if conversation.get("handoff_required"):
            return "handoff_required"
        return "unknown"
