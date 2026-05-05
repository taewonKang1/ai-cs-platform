# RAG 질문 API의 요청/응답 모양을 정의한다.
from pydantic import BaseModel, ConfigDict, Field


class SourceChunk(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    document_id: int | None = Field(default=None, alias="documentId")
    chunk_id: str | None = Field(default=None, alias="chunkId")
    title: str | None = None
    score: float | None = None


class RagAskRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    company_id: int = Field(alias="companyId")
    conversation_id: int | None = Field(default=None, alias="conversationId")
    question: str
    top_k: int = Field(default=5, alias="topK")


class RagAskResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    answer: str
    intent_name: str = Field(alias="intentName")
    handling_type: str = Field(alias="handlingType")
    confidence: float
    sources: list[SourceChunk] = []