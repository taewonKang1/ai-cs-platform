from fastapi import APIRouter, Depends

from app.core.security import verify_internal_api_key
from app.schemas.rag_schema import (
    RagAskRequest,
    RagAskResponse,
    RagSearchRequest,
    RagSearchResponse,
)
from app.services.rag_service import ask_rag, search_rag_sources

router = APIRouter()


@router.post("/search", response_model=RagSearchResponse)
def search_rag_api(
    request: RagSearchRequest,
    _: None = Depends(verify_internal_api_key),
):
    return search_rag_sources(request)


@router.post("/ask", response_model=RagAskResponse)
def ask_rag_api(
    request: RagAskRequest,
    _: None = Depends(verify_internal_api_key),
):
    return ask_rag(request)