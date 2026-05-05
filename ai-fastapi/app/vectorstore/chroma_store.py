from pathlib import Path
from typing import Any

from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.core.config import get_settings
from app.services.embedding_service import get_embedding_model


def get_chroma_store() -> Chroma:
    """
    Chroma Vector Store 객체를 생성한다.

    persist_directory를 지정했기 때문에
    data/chroma 폴더에 벡터 데이터가 저장된다.
    """
    settings = get_settings()

    Path(settings.chroma_dir).mkdir(parents=True, exist_ok=True)

    return Chroma(
        collection_name=settings.chroma_collection,
        embedding_function=get_embedding_model(),
        persist_directory=settings.chroma_dir,
    )


def build_chunk_id(
    company_id: int,
    document_id: int,
    chunk_index: int,
) -> str:
    """
    chunk마다 고유 ID를 만든다.

    예:
    company_1_doc_10_chunk_0
    """
    return f"company_{company_id}_doc_{document_id}_chunk_{chunk_index}"


def add_document_chunks(
    *,
    company_id: int,
    document_id: int,
    title: str,
    chunks: list[str],
) -> int:
    """
    문서 chunk들을 Chroma에 저장한다.

    핵심:
    metadata에 company_id를 반드시 넣는다.
    나중에 검색할 때 company_id로 필터링한다.
    """
    if not chunks:
        return 0

    store = get_chroma_store()

    documents: list[Document] = []
    ids: list[str] = []

    for index, chunk in enumerate(chunks):
        chunk_id = build_chunk_id(
            company_id=company_id,
            document_id=document_id,
            chunk_index=index,
        )

        ids.append(chunk_id)

        documents.append(
            Document(
                page_content=chunk,
                metadata={
                    "company_id": str(company_id),
                    "document_id": str(document_id),
                    "chunk_id": chunk_id,
                    "title": title,
                    "chunk_index": index,
                },
            )
        )

    store.add_documents(
        documents=documents,
        ids=ids,
    )

    return len(documents)


def search_similar_chunks(
    *,
    company_id: int,
    query: str,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """
    질문과 유사한 문서 chunk를 검색한다.

    핵심:
    filter={"company_id": str(company_id)}
    이 조건이 없으면 타 회사 문서가 검색될 수 있다.
    """
    store = get_chroma_store()

    results = store.similarity_search_with_score(
        query=query,
        k=top_k,
        filter={"company_id": str(company_id)},
    )

    normalized_results: list[dict[str, Any]] = []

    for document, distance in results:
        # Chroma의 score는 일반적으로 distance에 가까운 값이다.
        # MVP에서는 보기 쉽게 1 - distance 형태의 score를 임시로 사용한다.
        # 실제 운영에서는 vector DB별 score 해석을 정확히 맞춰야 한다.
        score = _distance_to_score(float(distance))

        normalized_results.append(
            {
                "content": document.page_content,
                "metadata": document.metadata,
                "distance": float(distance),
                "score": score,
            }
        )

    return normalized_results
  
def _distance_to_score(distance: float) -> float:
    """
    Chroma에서 반환하는 distance 값을 0~1 사이의 보기 쉬운 score로 변환한다.

    distance:
        작을수록 유사도가 높다.

    변환 방식:
        distance = 0   → score = 1.0
        distance = 1   → score = 0.5
        distance = 2   → score = 0.333
    """
    if distance < 0:
        distance = 0

    return round(1.0 / (1.0 + distance), 4)
  
def delete_document_chunks(
    *,
    company_id: int,
    document_id: int,
) -> int:
    """
    특정 회사의 특정 문서 chunk를 Chroma에서 삭제한다.

    문서를 다시 인덱싱하기 전에 호출하면
    중복 chunk 저장 문제를 줄일 수 있다.
    """
    store = get_chroma_store()

    existing = store.get(
        where=_document_filter(
            company_id=company_id,
            document_id=document_id,
        )
    )


    ids = existing.get("ids", [])

    if not ids:
        return 0

    store.delete(ids=ids)

    return len(ids)


def count_document_chunks(
    *,
    company_id: int,
    document_id: int,
) -> int:
    """
    특정 회사의 특정 문서 chunk 개수를 확인한다.
    테스트/디버깅용 함수다.
    """
    store = get_chroma_store()

    existing = store.get(
        where=_document_filter(
            company_id=company_id,
            document_id=document_id,
        )
    )


    return len(existing.get("ids", []))
  
def _document_filter(
    *,
    company_id: int,
    document_id: int,
) -> dict:
    return {
        "$and": [
            {"company_id": str(company_id)},
            {"document_id": str(document_id)},
        ]
    }