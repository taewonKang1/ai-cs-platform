# Defines Pydantic schemas for PII API requests, responses, entities, and debug output.
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class PIIEntity(BaseModel):
    type: str = Field(..., description="Entity type (e.g., PHONE, EMAIL)")
    value: Optional[str] = Field(
        None, description="Original value (for internal use only)"
    )
    mask: str = Field(..., description="Mask token (e.g., [PHONE_1])")
    start: int = Field(..., description="Start position in text")
    end: int = Field(..., description="End position in text")
    confidence: float = Field(..., description="Detection confidence (0-1)")
    detector: str = Field(..., description="Detector used")
    stage: Optional[str] = Field(None, description="Detection pipeline stage")
    reason: Optional[str] = Field(None, description="Detection or filtering reason")


class MaskRequest(BaseModel):
    trace_id: str = Field(..., description="Unique trace identifier")
    tenant_id: str = Field(..., description="Tenant identifier")
    text: str = Field(..., description="Text to process")
    language: str = Field("ko", description="Language code")
    custom_patterns: Optional[List[Dict[str, Any]]] = Field(
        None, description="Custom regex patterns"
    )
    options: Optional[Dict[str, Any]] = Field(None, description="Masking options")


class MaskResponse(BaseModel):
    trace_id: str = Field(..., description="Unique trace identifier")
    masked_text: str = Field(..., description="Masked text")
    has_pii: bool = Field(..., description="Whether PII was detected")
    risk_level: str = Field(..., description="Risk level: low, medium, high")
    entities: List[PIIEntity] = Field(..., description="Detected entities")
    failed_closed: bool = Field(
        False,
        description="Whether the first masking pass left suspicious PII and downstream LLM calls should be blocked",
    )
    residual_entities: List[PIIEntity] = Field(
        default_factory=list,
        description="Entities found by the post-mask paranoid second pass",
    )


class DetectRequest(BaseModel):
    trace_id: str = Field(..., description="Unique trace identifier")
    tenant_id: str = Field(..., description="Tenant identifier")
    text: str = Field(..., description="Text to process")
    language: str = Field("ko", description="Language code")
    custom_patterns: Optional[List[Dict[str, Any]]] = Field(
        None, description="Custom regex patterns"
    )
    options: Optional[Dict[str, Any]] = Field(None, description="Detection options")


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
    error: Optional[str] = Field(None, description="Invalid pattern reason")


class NLPDebugRequest(MaskRequest):
    include_tokens: bool = Field(
        True, description="Whether to include Korean NLP tokens in the response"
    )


class NLPToken(BaseModel):
    form: str = Field(..., description="Token surface form")
    tag: str = Field(..., description="Korean POS tag or fallback tag")
    start: int = Field(..., description="Start position in text")
    end: int = Field(..., description="End position in text")


class DebugEntity(BaseModel):
    type: str = Field(..., description="Entity type")
    value: str = Field(..., description="Matched value")
    start: int = Field(..., description="Start position in text")
    end: int = Field(..., description="End position in text")
    confidence: float = Field(..., description="Detection confidence (0-1)")
    detector: str = Field(..., description="Detector used")
    stage: Optional[str] = Field(None, description="Detection pipeline stage")
    reason: Optional[str] = Field(None, description="Detection or filtering reason")


class RecognizerDebugResult(BaseModel):
    recognizer: str = Field(..., description="Recognizer class name")
    entity_type: str = Field(..., description="Entity type handled by recognizer")
    stage: str = Field(..., description="Detection pipeline stage")
    enabled: bool = Field(..., description="Whether recognizer was enabled by options")
    skipped_reason: Optional[str] = Field(None, description="Reason when skipped")
    entities: List[DebugEntity] = Field(..., description="Raw recognizer results")


class NLPDebugResponse(BaseModel):
    trace_id: str = Field(..., description="Unique trace identifier")
    language: str = Field(..., description="Language code")
    nlp_engine: str = Field(..., description="Korean NLP engine used")
    tokens: List[NLPToken] = Field(..., description="Korean NLP tokens")
    recognizers: List[RecognizerDebugResult] = Field(
        ..., description="Raw results by recognizer"
    )
    raw_entities: List[DebugEntity] = Field(
        ..., description="Entities before confidence filtering and overlap merge"
    )
    filtered_out_entities: List[DebugEntity] = Field(
        ..., description="Entities removed by the confidence threshold"
    )
    merged_out_entities: List[DebugEntity] = Field(
        ..., description="Entities removed by overlap merge"
    )
    final_entities: List[DebugEntity] = Field(
        ..., description="Entities that will be used for masking"
    )
    masked_preview: str = Field(..., description="Masked text preview")
    risk_level: str = Field(..., description="Risk level after final entity merge")
