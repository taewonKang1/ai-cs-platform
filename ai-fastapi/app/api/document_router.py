# 문서 관련 API 주소
from fastapi import APIRouter, Depends, HTTPException

from app.core.security import verify_internal_api_key
from app.schemas.document_schema import DocumentIndexRequest, DocumentIndexResponse
from app.services.document_service import index_document

router = APIRouter()


@router.post("/index", response_model=DocumentIndexResponse)
def index_document_api(
    request: DocumentIndexRequest,
    _: None = Depends(verify_internal_api_key),
):
    try:
        return index_document(request)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc