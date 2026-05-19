"""RAG Answer Agent."""
from typing import Dict, Optional

from app.rag.pipeline import RAGPipeline
from app.schemas.agent import RAGResult


class RAGAgent:
    """Agent for grounded, citation-ready RAG answers."""

    INSUFFICIENT_EVIDENCE_REPLY = (
        "\uc815\ud655\ud55c \uadfc\uac70 \ubb38\uc11c\uac00 \ubd80\uc871\ud574 "
        "\uc0c1\ub2f4\uc6d0 \ud655\uc778\uc774 \ud544\uc694\ud569\ub2c8\ub2e4."
    )
    GENERATION_ERROR_REPLY = (
        "AI answer generation failed; human review is required."
    )

    def __init__(
        self,
        vector_store=None,
        llm_client=None,
        rag_pipeline: Optional[RAGPipeline] = None,
    ):
        from app.llm.openai_client import OpenAIClient
        from app.rag.store_factory import get_vector_store

        self.llm_client = llm_client or OpenAIClient()
        self.vector_store = vector_store or get_vector_store()
        self.rag_pipeline = rag_pipeline or RAGPipeline(self.vector_store)

    async def execute(
        self,
        trace_id: str,
        tenant_id: str,
        conversation_id: str,
        masked_message: str,
        intent: str,
        feature_flags: Dict[str, bool],
    ) -> Dict:
        """Execute RAG logic."""
        try:
            rag_context = await self.rag_pipeline.prepare(
                query=masked_message,
                tenant_id=tenant_id,
                intent=intent,
                limit=5,
            )
        except Exception as exc:
            return RAGResult(
                answer=self.INSUFFICIENT_EVIDENCE_REPLY,
                confidence=0.0,
                sources=[],
                evidence_score=0.0,
                rewritten_query=masked_message,
                retrieval_grade={
                    "label": "unavailable",
                    "score": 0.0,
                    "reasons": [type(exc).__name__],
                    "corrective_action": "handoff",
                },
            ).model_dump()
        documents = rag_context.documents
        retrieval_grade = rag_context.retrieval_grade

        if not documents or retrieval_grade.label == "incorrect":
            return RAGResult(
                answer=self.INSUFFICIENT_EVIDENCE_REPLY,
                confidence=0.0,
                sources=[document.to_dict() for document in documents],
                evidence_score=retrieval_grade.score,
                rewritten_query=rag_context.rewritten_query,
                retrieval_grade=retrieval_grade.to_dict(),
            ).model_dump()

        prompt = self._build_prompt(
            context=rag_context.context_text,
            masked_message=masked_message,
            intent=intent,
        )

        try:
            response = await self.llm_client.generate(
                prompt=prompt,
                temperature=0.2,
                max_tokens=900,
                model_tier="balanced",
            )
        except Exception:
            return RAGResult(
                answer=self.GENERATION_ERROR_REPLY,
                confidence=0.2,
                sources=[document.to_dict() for document in documents],
                evidence_score=retrieval_grade.score,
                rewritten_query=rag_context.rewritten_query,
                retrieval_grade=retrieval_grade.to_dict(),
            ).model_dump()

        confidence = self._confidence(retrieval_grade.label, retrieval_grade.score)
        return RAGResult(
            answer=response,
            confidence=confidence,
            sources=[document.to_dict() for document in documents],
            evidence_score=retrieval_grade.score,
            rewritten_query=rag_context.rewritten_query,
            retrieval_grade=retrieval_grade.to_dict(),
        ).model_dump()

    def _build_prompt(self, context: str, masked_message: str, intent: str) -> str:
        return f"""
You are a customer-support RAG answer agent.

Rules:
- Answer only from the provided context.
- Do not promise refunds, compensation, cancellation, or legal outcomes.
- If the context is not enough, say that a human agent must verify it.
- Keep the answer concise and customer-facing.
- Use citation labels from the context when useful.

Context:
{context}

Customer message:
{masked_message}

Intent:
{intent}
"""

    def _confidence(self, grade_label: str, grade_score: float) -> float:
        if grade_label == "correct":
            return min(0.9, max(0.55, grade_score))
        if grade_label == "ambiguous":
            return min(0.65, max(0.35, grade_score))
        return 0.0
