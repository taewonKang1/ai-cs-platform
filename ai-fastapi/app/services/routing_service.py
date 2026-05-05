# Intent 결과를 보고 다음 처리 방향을 결정하는 파일
from app.schemas.intent_schema import IntentClassifyResponse


HANDOFF_INTENTS = {
    "REFUND_REQUEST",
    "PAYMENT_ISSUE",
    "LOGIN_ISSUE",
    "HUMAN_HANDOFF",
    "UNKNOWN",
}


STATIC_RESPONSE_INTENTS = {
    "SMALL_TALK",
}


def should_handoff(intent: IntentClassifyResponse) -> bool:
    """
    상담원 연결이 필요한지 판단한다.

    MVP 기준:
    - 실제 업무 처리가 필요한 Intent는 상담원 연결
    - 결제/계정/환불 요청은 자동 처리하지 않음
    - Intent confidence가 낮으면 상담원 연결
    """
    if intent.intent_name in HANDOFF_INTENTS:
        return True

    if intent.confidence < 0.60:
        return True

    return False


def should_use_static_response(intent: IntentClassifyResponse) -> bool:
    """
    잡담/인사처럼 RAG 검색까지 갈 필요가 없는지 판단한다.
    """
    return intent.intent_name in STATIC_RESPONSE_INTENTS


def should_use_rag(intent: IntentClassifyResponse) -> bool:
    """
    RAG 검색으로 답변 가능한지 판단한다.
    """
    if should_handoff(intent):
        return False

    if should_use_static_response(intent):
        return False

    return intent.handling_type == "RAG"