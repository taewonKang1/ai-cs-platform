from pydantic import BaseModel, ConfigDict, Field


class RagSearchRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    company_id: int = Field(alias="companyId", ge=1)
    question: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, alias="topK", ge=1, le=20)


class RagSearchSource(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    document_id: int | None = Field(default=None, alias="documentId")
    chunk_id: str | None = Field(default=None, alias="chunkId")
    title: str | None = None
    score: float | None = None
    content: str


class RagSearchResponse(BaseModel):
    query: str
    sources: list[RagSearchSource]


class SourceChunk(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    document_id: int | None = Field(default=None, alias="documentId")
    chunk_id: str | None = Field(default=None, alias="chunkId")
    title: str | None = None
    score: float | None = None


class RagAskRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    company_id: int = Field(alias="companyId", ge=1)
    conversation_id: int | None = Field(default=None, alias="conversationId", ge=1)
    question: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, alias="topK", ge=1, le=20)


class RagAskResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    answer: str
    intent_name: str = Field(alias="intentName")
    handling_type: str = Field(alias="handlingType")
    confidence: float = Field(ge=0.0, le=1.0)
    sources: list[SourceChunk] = Field(default_factory=list)
    llm_provider: str | None = Field(default=None, alias="llmProvider")
    llm_model: str | None = Field(default=None, alias="llmModel")