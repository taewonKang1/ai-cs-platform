"""Retriever orchestration for hybrid search."""
from __future__ import annotations

import inspect
from typing import Dict, List

from app.rag.hybrid_search import HybridSearchEngine
from app.rag.models import RetrievedDocument


class HybridRetriever:
    """Retrieve tenant-scoped documents with vector and lexical signals."""

    def __init__(self, vector_store, search_engine: HybridSearchEngine | None = None):
        self.vector_store = vector_store
        self.search_engine = search_engine or HybridSearchEngine()

    async def search(
        self,
        query: str,
        tenant_id: str,
        limit: int = 5,
    ) -> List[RetrievedDocument]:
        vector_results = await self._vector_search(query, tenant_id, limit * 3)
        lexical_documents = await self._lexical_documents(tenant_id)
        return self.search_engine.search(
            query=query,
            vector_results=vector_results,
            lexical_documents=lexical_documents,
            limit=limit,
        )

    async def _vector_search(
        self,
        query: str,
        tenant_id: str,
        limit: int,
    ) -> List[Dict]:
        if hasattr(self.vector_store, "vector_search"):
            return await self.vector_store.vector_search(
                query=query,
                tenant_id=tenant_id,
                limit=limit,
            )
        return await self.vector_store.search(
            query=query,
            tenant_id=tenant_id,
            limit=limit,
        )

    async def _lexical_documents(self, tenant_id: str) -> List[Dict]:
        if hasattr(self.vector_store, "documents_for_tenant"):
            documents = self.vector_store.documents_for_tenant(tenant_id)
            if inspect.isawaitable(documents):
                documents = await documents
            return documents
        return []
