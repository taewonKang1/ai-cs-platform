# 문장이나 문서 chunk를 embedding vector로 바꾸는 역할
from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings

from app.core.config import get_settings


@lru_cache
def get_embedding_model() -> HuggingFaceEmbeddings:
    """
    Embedding 모델을 한 번만 로드해서 재사용한다.

    처음 호출 시 모델이 다운로드/로드될 수 있어 시간이 걸릴 수 있다.
    이후에는 캐시된 모델을 사용한다.
    """
    settings = get_settings()

    return HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        encode_kwargs={"normalize_embeddings": True},
    )


def embed_query(text: str) -> list[float]:
    """
    고객 질문 1개를 embedding vector로 변환한다.
    """
    embedding_model = get_embedding_model()
    return embedding_model.embed_query(text)


def embed_documents(texts: list[str]) -> list[list[float]]:
    """
    문서 chunk 여러 개를 embedding vector 리스트로 변환한다.
    """
    embedding_model = get_embedding_model()
    return embedding_model.embed_documents(texts)