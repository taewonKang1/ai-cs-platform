from fastapi import APIRouter, Depends

from app.core.security import verify_internal_api_key
from app.schemas.intent_schema import IntentClassifyRequest, IntentClassifyResponse
from app.services.intent_service import classify_intent

router = APIRouter()


@router.post("/classify", response_model=IntentClassifyResponse)
def classify_intent_api(
    request: IntentClassifyRequest,
    _: None = Depends(verify_internal_api_key),
):
    return classify_intent(request)