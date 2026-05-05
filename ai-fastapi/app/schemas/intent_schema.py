# Intent 분류 API의 요청/응답 모양을 정의한다.
from pydantic import BaseModel, ConfigDict, Field


class IntentClassifyRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    company_id: int = Field(alias="companyId", ge=1)
    message: str = Field(min_length=1, max_length=2000)


class IntentClassifyResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    intent_name: str = Field(alias="intentName")
    confidence: float = Field(ge=0.0, le=1.0)
    handling_type: str = Field(alias="handlingType")
    reason: str