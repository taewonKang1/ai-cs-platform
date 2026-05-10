from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any

from app.schemas.pii import (
    MaskRequest,
    MaskResponse,
    DetectRequest,
    DetectResponse,
    TestPatternRequest,
    TestPatternResponse,
)
from app.services.pii_service import PIIService
from app.core.config import settings

router = APIRouter()

# Dependency injection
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