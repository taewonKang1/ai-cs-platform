import logging

from app.llm.router import generate_llm_answer
from app.schemas.intent_schema import IntentClassifyRequest
from app.schemas.rag_schema import (
    RagAskRequest,
    RagAskResponse,
    RagSearchRequest,
    RagSearchResponse,
    RagSearchSource,
    SourceChunk,
)
from app.services.confidence_service import (
    calculate_answer_confidence,
    get_max_retrieval_score,
)
from app.services.handoff_service import build_handoff_answer, build_static_answer
from app.services.intent_service import classify_intent
from app.services.routing_service import should_handoff, should_use_static_response
from app.vectorstore.chroma_store import search_similar_chunks


logger = logging.getLogger(__name__)

def search_rag_sources(request: RagSearchRequest) -> RagSearchResponse:
    """
    고객 질문과 유사한 문서 chunk를 Chroma에서 검색한다.

    이 함수는 /api/ai/rag/search API에서 사용한다.
    LLM 답변은 생성하지 않고 검색 결과만 반환한다.
    """
    search_results = search_similar_chunks(
        company_id=request.company_id,
        query=request.question,
        top_k=request.top_k,
    )

    sources = [
        RagSearchSource(
            documentId=_safe_int(item["metadata"].get("document_id")),
            chunkId=item["metadata"].get("chunk_id"),
            title=item["metadata"].get("title"),
            score=item.get("score"),
            content=item["content"],
        )
        for item in search_results
    ]

    return RagSearchResponse(
        query=request.question,
        sources=sources,
    )


def ask_rag(request: RagAskRequest) -> RagAskResponse:
    """
    고객 질문을 받아 최종 AI 답변을 생성한다.

    처리 흐름:
    1. Intent 분류
    2. 정적 응답/상담원 연결/RAG 중 처리 방식 결정
    3. RAG 검색
    4. 검색 결과를 context로 구성
    5. LLM Provider Router를 통해 답변 생성
    6. 답변 + 출처 반환

    나중에 LangGraph로 전환하면 이 함수는 아래 node들로 나뉜다.

    classify_intent_node
    route_node
    retrieve_node
    generate_answer_node
    handoff_node
    confidence_node
    """
    intent = classify_intent(
        IntentClassifyRequest(
            companyId=request.company_id,
            message=request.question,
        )
    )

    if should_use_static_response(intent):
        return RagAskResponse(
            answer=build_static_answer(intent.intent_name),
            intentName=intent.intent_name,
            handlingType="STATIC_RESPONSE",
            confidence=intent.confidence,
            sources=[],
            llmProvider=None,
            llmModel=None,
        )

    if should_handoff(intent):
        return RagAskResponse(
            answer=build_handoff_answer(intent.intent_name),
            intentName=intent.intent_name,
            handlingType="HUMAN_HANDOFF",
            confidence=intent.confidence,
            sources=[],
            llmProvider=None,
            llmModel=None,
        )

    search_results = search_similar_chunks(
        company_id=request.company_id,
        query=request.question,
        top_k=request.top_k,
    )

    if not search_results:
        return RagAskResponse(
            answer="등록된 문서에서 관련 내용을 찾지 못했습니다. 상담원에게 연결해드릴게요.",
            intentName="UNKNOWN",
            handlingType="HUMAN_HANDOFF",
            confidence=0.30,
            sources=[],
            llmProvider=None,
            llmModel=None,
        )

    context = _build_context(search_results)

    sources = [
        SourceChunk(
            documentId=_safe_int(item["metadata"].get("document_id")),
            chunkId=item["metadata"].get("chunk_id"),
            title=item["metadata"].get("title"),
            score=item.get("score"),
        )
        for item in search_results
    ]

    try:
        llm_response = generate_llm_answer(
            question=request.question,
            context=context,
        )
    except Exception as exc:
        logger.exception("LLM answer generation failed: %s", exc)

        return RagAskResponse(
            answer=(
                "AI 답변 생성 중 문제가 발생했습니다. "
                "검색된 문서는 확인되었지만 정확한 안내를 위해 상담원에게 연결해드릴게요."
            ),
            intentName=intent.intent_name,
            handlingType="HUMAN_HANDOFF",
            confidence=0.30,
            sources=sources,
            llmProvider=None,
            llmModel=None,
        )

    retrieval_score = get_max_retrieval_score(search_results)

    confidence = calculate_answer_confidence(
        intent_confidence=intent.confidence,
        retrieval_score=retrieval_score,
        source_count=len(search_results),
    )

    return RagAskResponse(
        answer=llm_response.content,
        intentName=intent.intent_name,
        handlingType="RAG",
        confidence=confidence,
        sources=sources,
        llmProvider=llm_response.provider,
        llmModel=llm_response.model,
    )


def _build_context(search_results: list[dict]) -> str:
    """
    검색된 chunk들을 LLM에게 전달할 context 문자열로 만든다.
    """
    parts = []

    for index, item in enumerate(search_results, start=1):
        metadata = item["metadata"]
        title = metadata.get("title", "문서")
        chunk_id = metadata.get("chunk_id", "unknown")
        content = item["content"]

        parts.append(
            f"[문서 {index}]\n"
            f"제목: {title}\n"
            f"Chunk ID: {chunk_id}\n"
            f"내용:\n{content}"
        )

    return "\n\n---\n\n".join(parts)


def _safe_int(value) -> int | None:
    """
    Chroma metadata는 문자열로 저장되어 있을 수 있으므로
    int 변환이 가능한 값만 int로 바꾼다.
    """
    try:
        return int(value)
    except (TypeError, ValueError):
        return None