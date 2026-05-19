"""Qdrant-backed vector store."""
from typing import Dict, List, Optional
from uuid import NAMESPACE_URL, uuid5

from app.core.config import settings
from app.rag.embeddings import DeterministicEmbeddingProvider


class QdrantVectorStore:
    """Vector store implementation backed by Qdrant."""

    def __init__(
        self,
        url: Optional[str] = None,
        api_key: Optional[str] = None,
        collection_name: Optional[str] = None,
        embedding_provider: Optional[DeterministicEmbeddingProvider] = None,
    ):
        try:
            from qdrant_client import AsyncQdrantClient
        except ImportError as exc:
            raise RuntimeError(
                "qdrant-client is required when VECTOR_DB_TYPE=qdrant"
            ) from exc

        self.collection_name = collection_name or settings.qdrant_collection
        self.embedding_provider = embedding_provider or DeterministicEmbeddingProvider()
        self.client = AsyncQdrantClient(
            url=url or settings.qdrant_url,
            api_key=api_key or settings.qdrant_api_key,
        )
        self._collection_ready = False

    async def add_document(self, content: str, metadata: Dict = None):
        """Embed and upsert one knowledge chunk."""
        await self._ensure_collection()
        payload = self._payload(content=content, metadata=metadata or {})
        point = self._point_struct(
            content=content,
            metadata=payload,
            vector=await self.embedding_provider.embed(content),
        )
        await self.client.upsert(
            collection_name=self.collection_name,
            points=[point],
        )

    async def delete_document(self, tenant_id: str, doc_id: str) -> int:
        """Delete all Qdrant points for one tenant document."""
        await self._ensure_collection()
        from qdrant_client.models import FieldCondition, Filter, FilterSelector, MatchValue

        delete_filter = Filter(
            must=[
                FieldCondition(key="tenant_id", match=MatchValue(value=tenant_id)),
                FieldCondition(key="doc_id", match=MatchValue(value=doc_id)),
            ]
        )
        await self.client.delete(
            collection_name=self.collection_name,
            points_selector=FilterSelector(filter=delete_filter),
        )
        return 0

    async def search(self, query: str, tenant_id: str, limit: int = 5) -> List[Dict]:
        """Backward-compatible vector search entrypoint."""
        return await self.vector_search(query=query, tenant_id=tenant_id, limit=limit)

    async def vector_search(
        self,
        query: str,
        tenant_id: str,
        limit: int = 5,
    ) -> List[Dict]:
        """Search Qdrant by vector similarity with tenant filtering."""
        await self._ensure_collection()
        query_vector = await self.embedding_provider.embed(query)
        query_filter = self._tenant_filter(tenant_id)

        if hasattr(self.client, "query_points"):
            response = await self.client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                query_filter=query_filter,
                limit=limit,
                with_payload=True,
                with_vectors=False,
            )
            points = getattr(response, "points", response)
        else:
            points = await self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                query_filter=query_filter,
                limit=limit,
                with_payload=True,
                with_vectors=False,
            )

        return [self._point_to_document(point) for point in points]

    async def documents_for_tenant(self, tenant_id: str, limit: int = 1000) -> List[Dict]:
        """Return tenant documents for lexical BM25 retrieval."""
        await self._ensure_collection()
        records, _next_offset = await self.client.scroll(
            collection_name=self.collection_name,
            scroll_filter=self._tenant_filter(tenant_id),
            limit=limit,
            with_payload=True,
            with_vectors=False,
        )
        return [self._point_to_document(record) for record in records]

    async def _ensure_collection(self):
        if self._collection_ready:
            return

        from qdrant_client.models import Distance, VectorParams

        exists = await self.client.collection_exists(self.collection_name)
        if not exists:
            await self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=settings.embedding_dimension,
                    distance=Distance.COSINE,
                ),
            )
        self._collection_ready = True

    def _point_struct(self, content: str, metadata: Dict, vector: List[float]):
        from qdrant_client.models import PointStruct

        point_id = str(uuid5(NAMESPACE_URL, self._point_key(content, metadata)))
        return PointStruct(id=point_id, vector=vector, payload=metadata)

    def _payload(self, content: str, metadata: Dict) -> Dict:
        payload = dict(metadata)
        payload["content"] = content
        return payload

    def _point_key(self, content: str, metadata: Dict) -> str:
        doc_id = metadata.get("doc_id") or metadata.get("document_id") or "doc"
        chunk_id = metadata.get("chunk_id") or content
        tenant_id = metadata.get("tenant_id") or "global"
        return f"{tenant_id}:{doc_id}:{chunk_id}"

    def _tenant_filter(self, tenant_id: str):
        from qdrant_client.models import FieldCondition, Filter, MatchValue

        return Filter(
            must=[
                FieldCondition(
                    key="tenant_id",
                    match=MatchValue(value=tenant_id),
                )
            ]
        )

    def _point_to_document(self, point) -> Dict:
        payload = dict(getattr(point, "payload", None) or {})
        content = payload.pop("content", "")
        score = getattr(point, "score", 0.0)
        return {
            "content": content,
            "metadata": payload,
            "score": float(score or 0.0),
        }
