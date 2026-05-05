# 문서 인덱싱 API의 요청/응답 모양을 정의한다.
from pydantic import BaseModel, ConfigDict, Field


class DocumentIndexRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    company_id: int = Field(alias="companyId")
    document_id: int = Field(alias="documentId")
    file_path: str = Field(alias="filePath")
    title: str


class DocumentIndexResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    document_id: int = Field(alias="documentId")
    status: str
    chunk_count: int = Field(alias="chunkCount")
    sample_chunks: list[str] = Field(default_factory=list, alias="sampleChunks")