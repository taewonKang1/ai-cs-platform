"""
RAG Answer Agent
"""
from typing import Dict, List

from app.core.config import settings
from app.llm.openai_client import OpenAIClient
from app.rag.vector_store import VectorStore
from app.schemas.agent import RAGResult


class RAGAgent:
    """Agent for RAG-based answering"""

    def __init__(self, vector_store=None, llm_client=None):
        from app.llm.openai_client import OpenAIClient
        from app.rag.vector_store import VectorStore
        self.llm_client = llm_client or OpenAIClient()
        self.vector_store = vector_store or VectorStore()

    async def execute(
        self,
        trace_id: str,
        tenant_id: str,
        conversation_id: str,
        masked_message: str,
        intent: str,
        feature_flags: Dict[str, bool],
    ) -> Dict:
        """Execute RAG logic"""
        # Search relevant documents
        search_results = await self.vector_store.search(
            query=masked_message,
            tenant_id=tenant_id,
            limit=5,
        )

        # Prepare context
        context = "\n".join([doc["content"] for doc in search_results])

        # Generate answer
        prompt = f"""
        Based on the following context, answer the customer's question.

        Context:
        {context}

        Question: {masked_message}
        Intent: {intent}

        Provide a helpful, accurate answer. If you cannot answer based on the context, say so.
        """

        response = await self.llm_client.generate(
            prompt=prompt,
            temperature=0.3,
            max_tokens=1000,
        )

        # Calculate confidence (simplified)
        confidence = 0.8 if search_results else 0.3

        return RAGResult(
            answer=response,
            confidence=confidence,
            sources=search_results,
            evidence_score=confidence,
        ).dict()