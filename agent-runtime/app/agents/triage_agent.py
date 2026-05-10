"""
Inquiry Triage Agent
"""
import json
from typing import Dict

from app.core.config import settings
from app.llm.openai_client import OpenAIClient
from app.schemas.agent import TriageResult


class TriageAgent:
    """Agent for triaging customer inquiries"""

    def __init__(self, llm_client=None):
        from app.llm.openai_client import OpenAIClient
        self.llm_client = llm_client or OpenAIClient()

    async def execute(
        self,
        trace_id: str,
        tenant_id: str,
        conversation_id: str,
        masked_message: str,
        feature_flags: Dict[str, bool],
    ) -> Dict:
        """Execute triage logic"""
        # Prepare prompt
        prompt = f"""
        Analyze the following customer message and provide triage information.

        Message: {masked_message}

        Provide response in JSON format with:
        - intent: main intent (e.g., DELIVERY_DELAY, REFUND_REQUEST)
        - sub_intent: specific sub-intent if applicable
        - confidence: confidence score (0-1)
        - emotion: emotion analysis if detectable
        - risk: risk assessment
        - priority: HIGH/MEDIUM/LOW
        - decision: routing decisions (answer_allowed, handoff_required, etc.)
        - agent_route: list of next agents to call
        """

        # Call LLM
        response = await self.llm_client.generate(
            prompt=prompt,
            temperature=0.1,
            max_tokens=500,
        )

        # Parse response
        try:
            result = json.loads(response)
            return TriageResult(**result).dict()
        except Exception as e:
            # Fallback triage
            return {
                "intent": "GENERAL_INQUIRY",
                "sub_intent": None,
                "confidence": 0.5,
                "emotion": None,
                "risk": None,
                "priority": "MEDIUM",
                "decision": {
                    "answer_allowed": True,
                    "handoff_required": False,
                    "compensation_check_required": False,
                    "rag_required": True,
                    "grounding_check_required": False
                },
                "agent_route": ["RAG_ANSWER_AGENT"],
            }