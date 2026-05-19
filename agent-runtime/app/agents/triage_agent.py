"""Inquiry Triage Agent."""
from typing import Dict

from app.llm.json_utils import parse_json_object
from app.llm.structured_schemas import TRIAGE_SCHEMA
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
        """Execute triage logic."""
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

        try:
            if hasattr(self.llm_client, "generate_json"):
                result = await self.llm_client.generate_json(
                    prompt=prompt,
                    schema_name="triage_result",
                    schema=TRIAGE_SCHEMA,
                    temperature=0.1,
                    max_tokens=500,
                    model_tier="fast_low_cost",
                )
            else:
                response = await self.llm_client.generate(
                    prompt=prompt,
                    temperature=0.1,
                    max_tokens=500,
                    model_tier="fast_low_cost",
                )
                result = parse_json_object(response)
            return TriageResult(**result).model_dump()
        except Exception:
            return self._fallback_triage(masked_message)

    def _fallback_triage(self, masked_message: str) -> Dict:
        """Use deterministic triage when the LLM is unavailable or invalid."""
        text = masked_message.lower()
        intent = "GENERAL_INQUIRY"
        sub_intent = None
        risk_level = "LOW"
        risk_types = []
        priority = "MEDIUM"
        handoff_required = False
        compensation_check_required = False

        if any(token in text for token in ["개인정보", "privacy", "전화번호", "주민"]):
            intent = "PRIVACY_ISSUE"
            risk_level = "HIGH"
            risk_types.append("PRIVACY")
            priority = "HIGH"
            handoff_required = True
        elif any(token in text for token in ["고소", "소송", "법적", "소보원", "신고"]):
            intent = "LEGAL_RISK"
            risk_level = "HIGH"
            risk_types.append("LEGAL")
            priority = "HIGH"
            handoff_required = True
        elif any(token in text for token in ["상담원", "사람", "human", "agent"]):
            intent = "HUMAN_REQUEST"
            priority = "HIGH"
            handoff_required = True
        elif any(token in text for token in ["환불", "refund"]):
            intent = "REFUND_REQUEST"
            risk_level = "MEDIUM"
            risk_types.append("FINANCIAL")
            priority = "HIGH"
        elif any(token in text for token in ["교환", "exchange"]):
            intent = "EXCHANGE_REQUEST"
            risk_level = "MEDIUM"
            risk_types.append("FINANCIAL")
            priority = "HIGH"
        elif any(token in text for token in ["취소", "cancel"]):
            intent = "ORDER_CANCEL"
            risk_level = "MEDIUM"
            risk_types.append("FINANCIAL")
            priority = "HIGH"
        elif any(token in text for token in ["배송", "delivery", "tracking", "도착"]):
            intent = "DELIVERY_STATUS"
            priority = "MEDIUM"

        if any(token in text for token in ["보상", "compensation", "포인트"]):
            compensation_check_required = True
            risk_types.append("COMPENSATION")
            priority = "HIGH"

        risk = {"level": risk_level, "types": sorted(set(risk_types))}
        decision = {
            "answer_allowed": not handoff_required,
            "handoff_required": handoff_required,
            "compensation_check_required": compensation_check_required,
            "rag_required": not handoff_required,
            "grounding_check_required": not handoff_required,
        }
        agent_route = []
        if decision["rag_required"]:
            agent_route.append("RAG_ANSWER_AGENT")
        if decision["grounding_check_required"]:
            agent_route.append("EVIDENCE_VALIDATION_AGENT")
        if compensation_check_required:
            agent_route.append("COMPENSATION_POLICY_AGENT")
        if handoff_required:
            agent_route.append("HANDOFF_SUMMARY_AGENT")

        return TriageResult(
            intent=intent,
            sub_intent=sub_intent,
            confidence=0.55,
            emotion=None,
            risk=risk,
            priority=priority,
            decision=decision,
            agent_route=agent_route,
        ).model_dump()
