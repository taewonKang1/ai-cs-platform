"""Vector Store for RAG."""
from typing import Dict, List

import faiss
import numpy as np

from app.core.config import settings
from app.rag.embeddings import DeterministicEmbeddingProvider


class VectorStore:
    """Simple tenant-aware vector store using FAISS."""

    def __init__(self):
        self.index = faiss.IndexFlatL2(settings.embedding_dimension)
        self.documents: List[Dict] = []
        self.embedding_provider = DeterministicEmbeddingProvider()

    async def add_document(self, content: str, metadata: Dict = None):
        """Add document to vector store."""
        embedding = await self._get_embedding(content)
        self.index.add(np.array([embedding], dtype=np.float32))
        self.documents.append({
            "content": content,
            "metadata": metadata or {},
        })

    async def delete_document(self, tenant_id: str, doc_id: str) -> int:
        """Delete all chunks for a tenant document and rebuild the local index."""
        before_count = len(self.documents)
        self.documents = [
            document
            for document in self.documents
            if not self._matches_document(document, tenant_id, doc_id)
        ]
        deleted_count = before_count - len(self.documents)
        if deleted_count:
            await self._rebuild_index()
        return deleted_count

    async def search(self, query: str, tenant_id: str, limit: int = 5) -> List[Dict]:
        """Backward-compatible vector search entrypoint."""
        return await self.vector_search(query=query, tenant_id=tenant_id, limit=limit)

    async def vector_search(
        self,
        query: str,
        tenant_id: str,
        limit: int = 5,
    ) -> List[Dict]:
        """Search documents by vector similarity."""
        if not self.documents:
            return []

        query_embedding = await self._get_embedding(query)
        search_limit = min(max(limit * 5, limit), len(self.documents))
        distances, indices = self.index.search(
            np.array([query_embedding], dtype=np.float32),
            search_limit,
        )

        results = []
        for i, idx in enumerate(indices[0]):
            if idx < 0 or idx >= len(self.documents):
                continue

            doc = self.documents[idx]
            metadata = doc.get("metadata", {})
            doc_tenant_id = metadata.get("tenant_id")
            if doc_tenant_id and doc_tenant_id != tenant_id:
                continue

            distance = float(distances[0][i])
            results.append({
                **doc,
                "distance": distance,
                "score": 1.0 / (1.0 + max(distance, 0.0)),
            })
            if len(results) >= limit:
                break

        return results

    def documents_for_tenant(self, tenant_id: str) -> List[Dict]:
        """Return documents available to a tenant for lexical retrieval."""
        documents = []
        for document in self.documents:
            metadata = document.get("metadata", {})
            doc_tenant_id = metadata.get("tenant_id")
            if doc_tenant_id and doc_tenant_id != tenant_id:
                continue
            documents.append(document)
        return documents

    async def _add_sample_docs(self):
        """Add sample documents for local development and smoke tests."""
        sample_docs = [
            "Shipping usually takes 2-3 business days.",
            "Refund requests are available within 7 days after product receipt.",
            "Order cancellation is available before shipment begins.",
        ]
        for index, doc in enumerate(sample_docs, start=1):
            await self.add_document(
                doc,
                metadata={
                    "doc_id": "sample_policy",
                    "chunk_id": f"chunk_{index}",
                    "visibility": "customer_public",
                    "approved": True,
                },
            )

    async def _get_embedding(self, text: str) -> List[float]:
        """Get a deterministic local embedding.

        Production can replace this with a real embedding provider while keeping
        the store/search contract stable for tests and local development.
        """
        return await self.embedding_provider.embed(text)

    def _matches_document(self, document: Dict, tenant_id: str, doc_id: str) -> bool:
        metadata = document.get("metadata", {})
        return metadata.get("tenant_id") == tenant_id and (
            metadata.get("doc_id") == doc_id or metadata.get("document_id") == doc_id
        )

    async def _rebuild_index(self):
        self.index = faiss.IndexFlatL2(settings.embedding_dimension)
        for document in self.documents:
            embedding = await self._get_embedding(document.get("content", ""))
            self.index.add(np.array([embedding], dtype=np.float32))
