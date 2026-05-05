# 문서 인덱싱 API의 요청/응답 모양을 정의한다.
from pydantic import BaseModel, ConfigDict, Field


class DocumentIndexRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    company_id: int = Field(alias="companyId", ge=1)
    document_id: int = Field(alias="documentId", ge=1)
    file_path: str = Field(alias="filePath", min_length=1, max_length=1000)
    title: str = Field(min_length=1, max_length=200)


class DocumentIndexResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    document_id: int = Field(alias="documentId")
    status: str
    chunk_count: int = Field(alias="chunkCount", ge=0)
    sample_chunks: list[str] = Field(default_factory=list, alias="sampleChunks")