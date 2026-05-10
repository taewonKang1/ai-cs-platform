"""
Vector Store for RAG
"""
import faiss
import numpy as np
from typing import List, Dict

from app.llm.openai_client import OpenAIClient


class VectorStore:
    """Simple vector store using FAISS"""

    def __init__(self):
        self.index = faiss.IndexFlatL2(1536)  # OpenAI embedding dimension
        self.documents = []
        self.llm_client = OpenAIClient()

    async def add_document(self, content: str, metadata: Dict = None):
        """Add document to vector store"""
        # Generate embedding
        embedding = await self._get_embedding(content)

        # Add to index
        self.index.add(np.array([embedding], dtype=np.float32))
        self.documents.append({
            "content": content,
            "metadata": metadata or {},
        })

    async def search(self, query: str, tenant_id: str, limit: int = 5) -> List[Dict]:
        """Search relevant documents"""
        # Generate query embedding
        query_embedding = await self._get_embedding(query)

        # Search
        distances, indices = self.index.search(
            np.array([query_embedding], dtype=np.float32),
            limit
        )

        # Return results
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.documents):
                doc = self.documents[idx]
                results.append({
                    **doc,
                    "score": float(distances[0][i]),
                })

        return results

    async def _add_sample_docs(self):
        """Add sample documents for testing"""
        sample_docs = [
            "배송은 2-3일 소요됩니다.",
            "환불은 상품 수령 후 7일 이내 가능합니다.",
            "주문 취소는 배송 전까지 가능합니다.",
        ]
        for doc in sample_docs:
            await self.add_document(doc)

    async def _get_embedding(self, text: str) -> List[float]:
        """Get embedding for text using OpenAI"""
        # Note: In production, use proper embedding API
        # For simplicity, using a mock embedding
        import hashlib
        hash_obj = hashlib.md5(text.encode())
        hash_int = int(hash_obj.hexdigest(), 16)
        np.random.seed(hash_int % 2**32)
        return np.random.rand(1536).tolist()