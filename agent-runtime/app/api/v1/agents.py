"""Agent execution endpoints."""
from fastapi import APIRouter, HTTPException

from app.agents.main_agent import MainAgent
from app.schemas.agent import AgentExecuteRequest, AgentExecuteResponse

router = APIRouter()


@router.post("/execute", response_model=AgentExecuteResponse, response_model_by_alias=True)
async def execute_agent(request: AgentExecuteRequest):
    """Execute the real-time support agent workflow."""
    try:
        return await MainAgent().execute(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
