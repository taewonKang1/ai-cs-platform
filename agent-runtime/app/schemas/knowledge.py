"""Schemas for knowledge indexing."""
from typing import Any, Dict, List, Optional

from pydantic import AliasChoices, Field

from app.schemas.agent import AgentSchema


class ChunkingOptions(AgentSchema):
    """Text chunking options for indexing."""

    max_chars: int = Field(
        default=1200,
        ge=200,
        le=8000,
        validation_alias=AliasChoices("max_chars", "maxChars"),
        serialization_alias="maxChars",
    )
    overlap_chars: int = Field(
        default=160,
        ge=0,
        le=1000,
        validation_alias=AliasChoices("overlap_chars", "overlapChars"),
        serialization_alias="overlapChars",
    )


class KnowledgeDocument(AgentSchema):
    """Approved knowledge document to index."""

    doc_id: str = Field(
        validation_alias=AliasChoices("doc_id", "docId"),
        serialization_alias="docId",
    )
    content: str
    title: Optional[str] = None
    doc_type: str = Field(
        default="FAQ",
        validation_alias=AliasChoices("doc_type", "docType"),
        serialization_alias="docType",
    )
    policy_version: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("policy_version", "policyVersion"),
        serialization_alias="policyVersion",
    )
    visibility: str = "customer_public"
    approved: bool = True
    approved_by: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("approved_by", "approvedBy"),
        serialization_alias="approvedBy",
    )
    updated_at: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("updated_at", "updatedAt"),
        serialization_alias="updatedAt",
    )
    source_hash: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("source_hash", "sourceHash"),
        serialization_alias="sourceHash",
    )
    metadata: Dict[str, Any] = Field(default_factory=dict)


class KnowledgeIndexRequest(AgentSchema):
    """Request body for indexing approved knowledge documents."""

    trace_id: str = Field(
        validation_alias=AliasChoices("trace_id", "traceId"),
        serialization_alias="traceId",
    )
    tenant_id: str = Field(
        validation_alias=AliasChoices("tenant_id", "tenantId"),
        serialization_alias="tenantId",
    )
    documents: List[KnowledgeDocument]
    chunking: ChunkingOptions = Field(default_factory=ChunkingOptions)
    replace_existing: bool = Field(
        default=True,
        validation_alias=AliasChoices("replace_existing", "replaceExisting"),
        serialization_alias="replaceExisting",
    )


class IndexedDocumentResult(AgentSchema):
    """Per-document indexing result."""

    doc_id: str = Field(serialization_alias="docId")
    indexed_chunks: int = Field(serialization_alias="indexedChunks")
    skipped: bool = False
    reason: Optional[str] = None


class KnowledgeIndexResponse(AgentSchema):
    """Indexing response."""

    trace_id: str = Field(serialization_alias="traceId")
    tenant_id: str = Field(serialization_alias="tenantId")
    indexed_documents: int = Field(serialization_alias="indexedDocuments")
    indexed_chunks: int = Field(serialization_alias="indexedChunks")
    skipped_documents: int = Field(serialization_alias="skippedDocuments")
    results: List[IndexedDocumentResult]
    status: str
