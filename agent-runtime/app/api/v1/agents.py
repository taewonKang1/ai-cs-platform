"""
Agent execution endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.agents.triage_agent import TriageAgent
from app.agents.rag_agent import RAGAgent
from app.schemas.agent import AgentExecuteRequest, AgentExecuteResponse

router = APIRouter()


class ExecuteRequest(BaseModel):
    trace_id: str
    tenant_id: str
    conversation_id: str
    masked_message: str
    feature_flags: dict = {}


class ExecuteResponse(BaseModel):
    trace_id: str
    result: dict
    status: str


@router.post("/execute", response_model=ExecuteResponse)
async def execute_agent(request: ExecuteRequest):
    """Execute agent based on the request"""
    try:
        # Initialize agents
        triage_agent = TriageAgent()
        rag_agent = RAGAgent()

        # Triage first
        triage_result = await triage_agent.execute(
            trace_id=request.trace_id,
            tenant_id=request.tenant_id,
            conversation_id=request.conversation_id,
            masked_message=request.masked_message,
            feature_flags=request.feature_flags,
        )

        # If needs RAG
        if triage_result.get("decision", {}).get("rag_required", False):
            rag_result = await rag_agent.execute(
                trace_id=request.trace_id,
                tenant_id=request.tenant_id,
                conversation_id=request.conversation_id,
                masked_message=request.masked_message,
                intent=triage_result.get("intent"),
                feature_flags=request.feature_flags,
            )
            result = {**triage_result, "rag_answer": rag_result}
        else:
            result = triage_result

        return ExecuteResponse(
            trace_id=request.trace_id,
            result=result,
            status="success",
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))