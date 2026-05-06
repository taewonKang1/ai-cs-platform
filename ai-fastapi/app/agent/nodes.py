from app.agent.state import AgentState
from app.llm.router import generate_llm_answer
from app.schemas.intent_schema import IntentClassifyRequest
from app.services.confidence_service import (
    calculate_answer_confidence,
    get_max_retrieval_score,
)
from app.services.handoff_service import build_handoff_answer, build_static_answer
from app.services.intent_service import classify_intent
from app.services.routing_service import should_handoff, should_use_static_response
from app.vectorstore.chroma_store import search_similar_chunks


def classify_intent_node(state: AgentState) -> AgentState:
    intent = classify_intent(
        IntentClassifyRequest(
            companyId=state["company_id"],
            message=state["question"],
        )
    )

    return {
        "intent_name": intent.intent_name,
        "intent_confidence": intent.confidence,
        "handling_type": intent.handling_type,
    }


def route_after_intent(state: AgentState) -> str:
    class IntentLike:
        intent_name = state["intent_name"]
        confidence = state["intent_confidence"]
        handling_type = state["handling_type"]

    intent = IntentLike()

    if should_use_static_response(intent):
        return "static_response"

    if should_handoff(intent):
        return "handoff"

    return "rag"


def static_response_node(state: AgentState) -> AgentState:
    return {
        "answer": build_static_answer(state["intent_name"]),
        "confidence": state["intent_confidence"],
        "sources": [],
        "llm_provider": None,
        "llm_model": None,
    }


def handoff_node(state: AgentState) -> AgentState:
    return {
        "answer": build_handoff_answer(state["intent_name"]),
        "confidence": state["intent_confidence"],
        "sources": [],
        "llm_provider": None,
        "llm_model": None,
    }


def retrieve_node(state: AgentState) -> AgentState:
    search_results = search_similar_chunks(
        company_id=state["company_id"],
        query=state["question"],
        top_k=state.get("top_k", 5),
    )

    if not search_results:
        return {
            "intent_name": "UNKNOWN",
            "handling_type": "HUMAN_HANDOFF",
            "answer": "등록된 문서에서 관련 내용을 찾지 못했습니다. 상담원에게 연결해드릴게요.",
            "confidence": 0.30,
            "sources": [],
            "llm_provider": None,
            "llm_model": None,
            "route": "handoff",
        }

    return {
        "search_results": search_results,
    }


def build_context_node(state: AgentState) -> AgentState:
    parts = []

    for index, item in enumerate(state["search_results"], start=1):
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

    return {
        "context": "\n\n---\n\n".join(parts)
    }


def generate_answer_node(state: AgentState) -> AgentState:
    try:
        llm_response = generate_llm_answer(
            question=state["question"],
            context=state["context"],
        )

        return {
            "answer": llm_response.content,
            "llm_provider": llm_response.provider,
            "llm_model": llm_response.model,
        }

    except Exception as exc:
        return {
            "answer": "AI 답변 생성 중 문제가 발생했습니다. 상담원에게 연결해드릴게요.",
            "confidence": 0.30,
            "llm_provider": None,
            "llm_model": None,
            "error": str(exc),
        }


def confidence_node(state: AgentState) -> AgentState:
    search_results = state.get("search_results", [])
    retrieval_score = get_max_retrieval_score(search_results)

    confidence = calculate_answer_confidence(
        intent_confidence=state.get("intent_confidence", 0.0),
        retrieval_score=retrieval_score,
        source_count=len(search_results),
    )

    sources = []

    for item in search_results:
        metadata = item["metadata"]
        sources.append(
            {
                "documentId": _safe_int(metadata.get("document_id")),
                "chunkId": metadata.get("chunk_id"),
                "title": metadata.get("title"),
                "score": item.get("score"),
            }
        )

    return {
        "confidence": confidence,
        "sources": sources,
    }


def _safe_int(value) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None