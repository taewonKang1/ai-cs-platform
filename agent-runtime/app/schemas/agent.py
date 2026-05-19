"""Pydantic schemas for Agent Runtime."""
from typing import Any, Dict, List, Optional

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class AgentSchema(BaseModel):
    """Base schema with camelCase compatibility for the Java backend."""

    model_config = ConfigDict(populate_by_name=True)


class AgentExecuteRequest(AgentSchema):
    """Request schema for agent execution"""
    trace_id: str = Field(
        validation_alias=AliasChoices("trace_id", "traceId"),
        serialization_alias="traceId",
    )
    tenant_id: str = Field(
        validation_alias=AliasChoices("tenant_id", "tenantId"),
        serialization_alias="tenantId",
    )
    conversation_id: str = Field(
        validation_alias=AliasChoices("conversation_id", "conversationId"),
        serialization_alias="conversationId",
    )
    masked_message: str = Field(
        validation_alias=AliasChoices("masked_message", "maskedMessage"),
        serialization_alias="maskedMessage",
    )
    conversation_summary: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("conversation_summary", "conversationSummary"),
        serialization_alias="conversationSummary",
    )
    feature_flags: Dict[str, bool] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("feature_flags", "featureFlags"),
        serialization_alias="featureFlags",
    )
    tenant_policy_summary: Dict[str, Any] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("tenant_policy_summary", "tenantPolicySummary"),
        serialization_alias="tenantPolicySummary",
    )


class AgentExecuteResponse(AgentSchema):
    """Response schema for agent execution"""
    trace_id: str = Field(serialization_alias="traceId")
    intent: str
    risk_level: str = Field(serialization_alias="riskLevel")
    priority: str
    answer_allowed: bool = Field(serialization_alias="answerAllowed")
    handoff_required: bool = Field(serialization_alias="handoffRequired")
    reply: str
    evidence: List[Dict[str, Any]] = Field(default_factory=list)
    tool_plan: List[Dict[str, Any]] = Field(
        default_factory=list,
        serialization_alias="toolPlan",
    )
    usage: Dict[str, Any] = Field(default_factory=dict)


class TriageResult(AgentSchema):
    """Schema for triage agent result"""
    intent: str
    sub_intent: Optional[str]
    confidence: float
    emotion: Optional[Dict[str, Any]]
    risk: Optional[Dict[str, Any]]
    priority: str
    decision: Dict[str, Any]
    agent_route: list[str]


class RAGResult(AgentSchema):
    """Schema for RAG agent result"""
    answer: str
    confidence: float
    sources: list[Dict[str, Any]]
    evidence_score: float
    rewritten_query: Optional[str] = None
    retrieval_grade: Optional[Dict[str, Any]] = None


class EvidenceValidationResult(AgentSchema):
    """Schema for evidence validation output."""

    grounding_score: float
    answer_allowed: bool
    handoff_required: bool
    issues: List[Dict[str, Any]] = Field(default_factory=list)


class HandoffSummaryResult(AgentSchema):
    """Schema for a handoff summary passed to human agents."""

    summary: str
    intent: str
    risk_level: str = Field(serialization_alias="riskLevel")
    emotion_level: str = Field(serialization_alias="emotionLevel")
    previous_actions: List[str] = Field(
        default_factory=list,
        serialization_alias="previousActions",
    )
    recommended_action: str = Field(serialization_alias="recommendedAction")
