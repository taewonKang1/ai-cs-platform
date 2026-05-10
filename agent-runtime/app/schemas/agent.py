"""
Pydantic schemas for Agent Runtime
"""
from typing import Dict, Optional

from pydantic import BaseModel


class AgentExecuteRequest(BaseModel):
    """Request schema for agent execution"""
    trace_id: str
    tenant_id: str
    conversation_id: str
    masked_message: str
    feature_flags: Dict[str, bool] = {}


class AgentExecuteResponse(BaseModel):
    """Response schema for agent execution"""
    trace_id: str
    result: Dict
    status: str


class TriageResult(BaseModel):
    """Schema for triage agent result"""
    intent: str
    sub_intent: Optional[str]
    confidence: float
    emotion: Optional[Dict]
    risk: Optional[Dict]
    priority: str
    decision: Dict
    agent_route: list[str]


class RAGResult(BaseModel):
    """Schema for RAG agent result"""
    answer: str
    confidence: float
    sources: list[Dict]
    evidence_score: float