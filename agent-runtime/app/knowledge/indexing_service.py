"""Knowledge indexing service."""
import hashlib
from typing import Dict

from app.knowledge.chunker import TextChunker
from app.rag.store_factory import get_vector_store
from app.schemas.knowledge import (
    IndexedDocumentResult,
    KnowledgeDocument,
    KnowledgeIndexRequest,
    KnowledgeIndexResponse,
)


class KnowledgeIndexingService:
    """Validate, chunk, and index approved knowledge documents."""

    def __init__(self, vector_store=None, chunker: TextChunker = None):
        self.vector_store = vector_store or get_vector_store()
        self.chunker = chunker or TextChunker()

    async def index(self, request: KnowledgeIndexRequest) -> KnowledgeIndexResponse:
        indexed_documents = 0
        indexed_chunks = 0
        skipped_documents = 0
        results = []

        for document in request.documents:
            if not document.approved:
                skipped_documents += 1
                results.append(IndexedDocumentResult(
                    doc_id=document.doc_id,
                    indexed_chunks=0,
                    skipped=True,
                    reason="document_not_approved",
                ))
                continue

            chunks = self.chunker.split(
                document.content,
                max_chars=request.chunking.max_chars,
                overlap_chars=request.chunking.overlap_chars,
            )
            if not chunks:
                skipped_documents += 1
                results.append(IndexedDocumentResult(
                    doc_id=document.doc_id,
                    indexed_chunks=0,
                    skipped=True,
                    reason="empty_content",
                ))
                continue

            if request.replace_existing and hasattr(self.vector_store, "delete_document"):
                await self.vector_store.delete_document(
                    tenant_id=request.tenant_id,
                    doc_id=document.doc_id,
                )

            for chunk in chunks:
                await self.vector_store.add_document(
                    content=chunk.content,
                    metadata=self._metadata(
                        tenant_id=request.tenant_id,
                        document=document,
                        chunk_id=chunk.chunk_id,
                        chunk_index=chunk.index,
                    ),
                )

            indexed_documents += 1
            indexed_chunks += len(chunks)
            results.append(IndexedDocumentResult(
                doc_id=document.doc_id,
                indexed_chunks=len(chunks),
            ))

        return KnowledgeIndexResponse(
            trace_id=request.trace_id,
            tenant_id=request.tenant_id,
            indexed_documents=indexed_documents,
            indexed_chunks=indexed_chunks,
            skipped_documents=skipped_documents,
            results=results,
            status="success",
        )

    def _metadata(
        self,
        tenant_id: str,
        document: KnowledgeDocument,
        chunk_id: str,
        chunk_index: int,
    ) -> Dict:
        metadata = dict(document.metadata)
        metadata.update({
            "tenant_id": tenant_id,
            "doc_id": document.doc_id,
            "document_id": document.doc_id,
            "chunk_id": chunk_id,
            "chunk_index": chunk_index,
            "title": document.title,
            "doc_type": document.doc_type,
            "policy_version": document.policy_version,
            "visibility": document.visibility,
            "approved": document.approved,
            "approved_by": document.approved_by,
            "updated_at": document.updated_at,
            "source_hash": document.source_hash or self._source_hash(document.content),
        })
        return {key: value for key, value in metadata.items() if value is not None}

    def _source_hash(self, content: str) -> str:
        return hashlib.sha256(content.encode("utf-8")).hexdigest()
