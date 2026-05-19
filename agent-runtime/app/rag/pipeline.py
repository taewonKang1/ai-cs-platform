"""Production-oriented RAG pipeline composition."""
from typing import Optional

from app.rag.context_builder import ContextBuilder
from app.rag.grounding_checker import RetrievalGrader
from app.rag.models import RAGContext
from app.rag.query_rewrite import QueryRewriter
from app.rag.reranker import EvidenceReranker
from app.rag.retriever import HybridRetriever


class RAGPipeline:
    """Rewrite, retrieve, rerank, grade, and build context."""

    def __init__(
        self,
        vector_store,
        query_rewriter: Optional[QueryRewriter] = None,
        retriever: Optional[HybridRetriever] = None,
        reranker: Optional[EvidenceReranker] = None,
        retrieval_grader: Optional[RetrievalGrader] = None,
        context_builder: Optional[ContextBuilder] = None,
    ):
        self.query_rewriter = query_rewriter or QueryRewriter()
        self.retriever = retriever or HybridRetriever(vector_store)
        self.reranker = reranker or EvidenceReranker()
        self.retrieval_grader = retrieval_grader or RetrievalGrader()
        self.context_builder = context_builder or ContextBuilder()

    async def prepare(
        self,
        query: str,
        tenant_id: str,
        intent: str,
        limit: int = 5,
    ) -> RAGContext:
        rewritten_query = self.query_rewriter.rewrite(query, intent=intent)
        documents = await self.retriever.search(
            query=rewritten_query,
            tenant_id=tenant_id,
            limit=limit,
        )
        documents = self.reranker.rerank(
            documents,
            limit=limit,
            intent=intent,
            query=rewritten_query,
        )
        retrieval_grade = self.retrieval_grader.grade(documents)
        context_text = self.context_builder.build(documents)

        return RAGContext(
            rewritten_query=rewritten_query,
            documents=documents,
            context_text=context_text,
            retrieval_grade=retrieval_grade,
        )
