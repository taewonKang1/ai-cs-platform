# Defines FastAPI API routes for PII masking, detection, pattern testing, and NLP debugging.
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException

from app.schemas.pii import (
    DetectRequest,
    DetectResponse,
    MaskRequest,
    MaskResponse,
    NLPDebugRequest,
    NLPDebugResponse,
    TestPatternRequest,
    TestPatternResponse,
)
from app.services.pii_service import PIIService

router = APIRouter()


# Dependency injection
@lru_cache(maxsize=1)
def get_pii_service() -> PIIService:
    return PIIService()


@router.post("/pii/mask", response_model=MaskResponse)
async def mask_pii(
    request: MaskRequest,
    service: PIIService = Depends(get_pii_service),
) -> MaskResponse:
    """Mask personal information in text"""
    try:
        return await service.mask_text(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Masking failed: {str(e)}")


@router.post("/pii/detect", response_model=DetectResponse)
async def detect_pii(
    request: DetectRequest,
    service: PIIService = Depends(get_pii_service),
) -> DetectResponse:
    """Detect personal information in text without masking"""
    try:
        return await service.detect_text(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Detection failed: {str(e)}")


@router.post("/pii/debug/nlp", response_model=NLPDebugResponse)
async def debug_nlp(
    request: NLPDebugRequest,
    service: PIIService = Depends(get_pii_service),
) -> NLPDebugResponse:
    """Inspect Korean NLP tokens and PII detection pipeline steps."""
    try:
        return await service.debug_nlp(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"NLP debug failed: {str(e)}")


@router.post("/pii/test-pattern", response_model=TestPatternResponse)
async def test_pattern(
    request: TestPatternRequest,
    service: PIIService = Depends(get_pii_service),
) -> TestPatternResponse:
    """Test custom regex pattern"""
    try:
        return await service.test_pattern(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pattern test failed: {str(e)}")
