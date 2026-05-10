from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class PIIEntity(BaseModel):
    type: str = Field(..., description="Entity type (e.g., PHONE, EMAIL)")
    value: Optional[str] = Field(None, description="Original value (for internal use only)")
    mask: str = Field(..., description="Mask token (e.g., [PHONE_1])")
    start: int = Field(..., description="Start position in text")
    end: int = Field(..., description="End position in text")
    confidence: float = Field(..., description="Detection confidence (0-1)")
    detector: str = Field(..., description="Detector used")


class MaskRequest(BaseModel):
    trace_id: str = Field(..., description="Unique trace identifier")
    tenant_id: str = Field(..., description="Tenant identifier")
    text: str = Field(..., description="Text to process")
    language: str = Field("ko", description="Language code")
    custom_patterns: Optional[List[Dict[str, Any]]] = Field(
        None, description="Custom regex patterns"
    )
    options: Optional[Dict[str, bool]] = Field(
        None, description="Masking options"
    )


class MaskResponse(BaseModel):
    trace_id: str = Field(..., description="Unique trace identifier")
    masked_text: str = Field(..., description="Masked text")
    has_pii: bool = Field(..., description="Whether PII was detected")
    risk_level: str = Field(..., description="Risk level: low, medium, high")
    entities: List[PIIEntity] = Field(..., description="Detected entities")


class DetectRequest(BaseModel):
    trace_id: str = Field(..., description="Unique trace identifier")
    tenant_id: str = Field(..., description="Tenant identifier")
    text: str = Field(..., description="Text to process")
    language: str = Field("ko", description="Language code")
    custom_patterns: Optional[List[Dict[str, Any]]] = Field(
        None, description="Custom regex patterns"
    )


class DetectResponse(BaseModel):
    trace_id: str = Field(..., description="Unique trace identifier")
    has_pii: bool = Field(..., description="Whether PII was detected")
    risk_level: str = Field(..., description="Risk level: low, medium, high")
    entities: List[PIIEntity] = Field(..., description="Detected entities")


class TestPatternRequest(BaseModel):
    tenant_id: str = Field(..., description="Tenant identifier")
    entity_type: str = Field(..., description="Entity type to test")
    pattern: str = Field(..., description="Regex pattern")
    test_text: str = Field(..., description="Test text")


class TestPatternResponse(BaseModel):
    matches: List[str] = Field(..., description="Matched strings")
    valid: bool = Field(..., description="Whether pattern is valid")