"""Knowledge document endpoints."""
from fastapi import APIRouter, HTTPException

from app.knowledge.indexing_service import KnowledgeIndexingService
from app.schemas.knowledge import KnowledgeIndexRequest, KnowledgeIndexResponse

router = APIRouter()


@router.post(
    "/documents/index",
    response_model=KnowledgeIndexResponse,
    response_model_by_alias=True,
)
async def index_knowledge_documents(request: KnowledgeIndexRequest):
    """Index approved knowledge documents into the configured vector store."""
    try:
        return await KnowledgeIndexingService().index(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
