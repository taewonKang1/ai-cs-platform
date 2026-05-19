"""Main agent orchestration for real-time customer support."""
import time
from typing import Dict, List, Optional

from app.agents.compensation_policy_agent import CompensationPolicyAgent
from app.agents.evidence_validation_agent import EvidenceValidationAgent
from app.agents.handoff_summary_agent import HandoffSummaryAgent
from app.agents.rag_agent import RAGAgent
from app.agents.tool_plan_agent import ToolPlanAgent
from app.agents.triage_agent import TriageAgent
from app.observability.tracing import TraceRecorder
from app.rag.citation_builder import CitationBuilder
from app.safety.pii_guard import PIIGuard
from app.schemas.agent import AgentExecuteRequest, AgentExecuteResponse


class MainAgent:
    """Coordinate triage, RAG, validation, tool planning, and handoff."""

    SAFE_HANDOFF_REPLY = "정확한 확인을 위해 상담원에게 연결하겠습니다."

    def __init__(
        self,
        triage_agent: Optional[TriageAgent] = None,
        rag_agent: Optional[RAGAgent] = None,
        evidence_validation_agent: Optional[EvidenceValidationAgent] = None,
        tool_plan_agent: Optional[ToolPlanAgent] = None,
        handoff_summary_agent: Optional[HandoffSummaryAgent] = None,
        compensation_policy_agent: Optional[CompensationPolicyAgent] = None,
        citation_builder: Optional[CitationBuilder] = None,
        trace_recorder: Optional[TraceRecorder] = None,
        pii_guard: Optional[PIIGuard] = None,
    ):
        self.triage_agent = triage_agent or TriageAgent()
        self.rag_agent = rag_agent or RAGAgent()
        self.evidence_validation_agent = (
            evidence_validation_agent or EvidenceValidationAgent()
        )
        self.tool_plan_agent = tool_plan_agent or ToolPlanAgent()
        self.handoff_summary_agent = handoff_summary_agent or HandoffSummaryAgent()
        self.compensation_policy_agent = (
            compensation_policy_agent or CompensationPolicyAgent()
        )
        self.citation_builder = citation_builder or CitationBuilder()
        self.trace_recorder = trace_recorder or TraceRecorder()
        self.pii_guard = pii_guard or PIIGuard()

    async def execute(self, request: AgentExecuteRequest) -> AgentExecuteResponse:
        """Execute the real-time agent workflow."""
        started_at = time.perf_counter()
        feature_flags = request.feature_flags
        pii_check = self.pii_guard.inspect(request.masked_message)
        if pii_check["has_unmasked_pii"]:
            return self._pii_fail_closed_response(
                request=request,
                started_at=started_at,
                pii_check=pii_check,
            )

        triage_result = await self.triage_agent.execute(
            trace_id=request.trace_id,
            tenant_id=request.tenant_id,
            conversation_id=request.conversation_id,
            masked_message=request.masked_message,
            feature_flags=feature_flags,
        )

        tool_plan = await self.tool_plan_agent.execute(
            trace_id=request.trace_id,
            tenant_id=request.tenant_id,
            masked_message=request.masked_message,
            triage_result=triage_result,
            feature_flags=feature_flags,
        )

        rag_result = await self._run_rag_if_needed(request, triage_result)
        validation_result = await self.evidence_validation_agent.execute(
            triage_result=triage_result,
            rag_result=rag_result,
        )

        compensation = await self._run_compensation_if_needed(
            triage_result=triage_result,
            tenant_policy_summary=request.tenant_policy_summary,
            feature_flags=feature_flags,
        )
        if compensation:
            tool_plan.append({
                "tool": "compensation_policy_review",
                "mode": "RECOMMEND",
                "args": compensation,
                "approval_required": True,
            })

        handoff_required = bool(validation_result.get("handoff_required", False))
        answer_allowed = bool(validation_result.get("answer_allowed", False))
        reply = self._reply(rag_result, answer_allowed)
        route = self._route(triage_result, rag_result, validation_result, tool_plan)
        handoff_summary = None

        if handoff_required and feature_flags.get("handoff_summary", True):
            handoff_summary = await self.handoff_summary_agent.execute(
                masked_message=request.masked_message,
                triage_result=triage_result,
                validation_result=validation_result,
                tool_plan=tool_plan,
            )

        usage = self._usage(
            started_at=started_at,
            route=route,
            triage_result=triage_result,
            rag_result=rag_result,
            validation_result=validation_result,
            handoff_summary=handoff_summary,
        )
        self.trace_recorder.record_summary(
            trace_id=request.trace_id,
            tenant_id=request.tenant_id,
            route=route,
            latency_ms=usage["latency_ms"],
            evidence_score=usage.get("grounding_score", 0.0),
            handoff_required=handoff_required,
            handoff_reason=self._handoff_reason(validation_result),
            model_tier=usage.get("model_tier", "unknown"),
            token_usage=usage.get("token_usage", {}),
        )

        return AgentExecuteResponse(
            trace_id=request.trace_id,
            intent=triage_result.get("intent", "UNKNOWN"),
            risk_level=self._risk_level(triage_result),
            priority=triage_result.get("priority", "MEDIUM"),
            answer_allowed=answer_allowed,
            handoff_required=handoff_required,
            reply=reply,
            evidence=self._evidence(rag_result),
            tool_plan=tool_plan,
            usage=usage,
        )

    async def _run_rag_if_needed(
        self,
        request: AgentExecuteRequest,
        triage_result: Dict,
    ) -> Optional[Dict]:
        decision = triage_result.get("decision", {})
        if not feature_enabled(request.feature_flags, "rag_answer", default=True):
            return None
        if not decision.get("rag_required", False):
            return None

        return await self.rag_agent.execute(
            trace_id=request.trace_id,
            tenant_id=request.tenant_id,
            conversation_id=request.conversation_id,
            masked_message=request.masked_message,
            intent=triage_result.get("intent", "UNKNOWN"),
            feature_flags=request.feature_flags,
        )

    async def _run_compensation_if_needed(
        self,
        triage_result: Dict,
        tenant_policy_summary: Dict,
        feature_flags: Dict[str, bool],
    ) -> Optional[Dict]:
        decision = triage_result.get("decision", {})
        if not feature_enabled(feature_flags, "compensation_agent", default=False):
            return None
        if not decision.get("compensation_check_required", False):
            return None
        return await self.compensation_policy_agent.execute(
            triage_result=triage_result,
            tenant_policy_summary=tenant_policy_summary,
        )

    def _reply(self, rag_result: Optional[Dict], answer_allowed: bool) -> str:
        if not answer_allowed:
            return self.SAFE_HANDOFF_REPLY
        if rag_result and rag_result.get("answer"):
            return rag_result["answer"]
        return self.SAFE_HANDOFF_REPLY

    def _route(
        self,
        triage_result: Dict,
        rag_result: Optional[Dict],
        validation_result: Dict,
        tool_plan: List[Dict],
    ) -> List[str]:
        route = ["INQUIRY_TRIAGE_AGENT"]
        if rag_result is not None:
            route.append("RAG_ANSWER_AGENT")
        route.append("EVIDENCE_VALIDATION_AGENT")
        if tool_plan:
            route.append("TOOL_PLAN_AGENT")
        if validation_result.get("handoff_required", False):
            route.append("HANDOFF_SUMMARY_AGENT")
        return route

    def _risk_level(self, triage_result: Dict) -> str:
        risk = triage_result.get("risk") or {}
        return str(risk.get("level") or "MEDIUM").upper()

    def _evidence(self, rag_result: Optional[Dict]) -> List[Dict]:
        if not rag_result:
            return []

        return self.citation_builder.build_from_sources(rag_result.get("sources") or [])

    def _usage(
        self,
        started_at: float,
        route: List[str],
        triage_result: Dict,
        rag_result: Optional[Dict],
        validation_result: Dict,
        handoff_summary: Optional[Dict],
    ) -> Dict:
        latency_ms = int((time.perf_counter() - started_at) * 1000)
        model_tier = "balanced" if rag_result else "fast_low_cost"
        estimated_credits = 1.0
        if rag_result:
            estimated_credits += 1.0
        if validation_result.get("handoff_required", False):
            estimated_credits += 0.5

        usage = {
            "model_tier": model_tier,
            "estimated_credits": estimated_credits,
            "latency_ms": latency_ms,
            "agent_route": route,
            "triage_confidence": triage_result.get("confidence", 0.0),
            "grounding_score": validation_result.get("grounding_score", 0.0),
            "validation_issues": validation_result.get("issues", []),
            "handoff_reason": self._handoff_reason(validation_result),
            "token_usage": self._token_usage(),
        }
        if rag_result:
            usage["rag_confidence"] = rag_result.get("confidence", 0.0)
            usage["rewritten_query"] = rag_result.get("rewritten_query")
            usage["retrieval_grade"] = rag_result.get("retrieval_grade")
        if handoff_summary:
            usage["handoff_summary"] = handoff_summary
        return usage

    def _handoff_reason(self, validation_result: Dict) -> Optional[str]:
        issues = validation_result.get("issues") or []
        for issue in issues:
            if issue.get("severity") == "blocker":
                return issue.get("code")
        return None

    def _token_usage(self) -> Dict:
        usage = {}
        for agent in (self.triage_agent, self.rag_agent, self.compensation_policy_agent):
            llm_client = getattr(agent, "llm_client", None)
            last_usage = getattr(llm_client, "last_usage", None)
            if isinstance(last_usage, dict) and last_usage:
                usage[agent.__class__.__name__] = last_usage
        return usage

    def _pii_fail_closed_response(
        self,
        request: AgentExecuteRequest,
        started_at: float,
        pii_check: Dict,
    ) -> AgentExecuteResponse:
        latency_ms = int((time.perf_counter() - started_at) * 1000)
        route = ["PII_GUARD", "HANDOFF_SUMMARY_AGENT"]
        usage = {
            "model_tier": "no_ai",
            "estimated_credits": 0.5,
            "latency_ms": latency_ms,
            "agent_route": route,
            "grounding_score": 0.0,
            "handoff_reason": "unmasked_pii_detected",
            "validation_issues": [
                {
                    "code": "unmasked_pii_detected",
                    "severity": "blocker",
                    "findings": pii_check["findings"],
                }
            ],
            "token_usage": {},
        }
        self.trace_recorder.record_summary(
            trace_id=request.trace_id,
            tenant_id=request.tenant_id,
            route=route,
            latency_ms=latency_ms,
            evidence_score=0.0,
            handoff_required=True,
            handoff_reason="unmasked_pii_detected",
            model_tier="no_ai",
            token_usage={},
        )
        return AgentExecuteResponse(
            trace_id=request.trace_id,
            intent="PRIVACY_ISSUE",
            risk_level="HIGH",
            priority="HIGH",
            answer_allowed=False,
            handoff_required=True,
            reply=self.SAFE_HANDOFF_REPLY,
            evidence=[],
            tool_plan=[],
            usage=usage,
        )


def feature_enabled(
    feature_flags: Dict[str, bool],
    name: str,
    default: bool,
) -> bool:
    """Read feature flags while preserving explicit false values."""
    if name not in feature_flags:
        return default
    return bool(feature_flags[name])
