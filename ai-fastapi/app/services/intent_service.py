# 실제 Intent 분류 로직
from app.schemas.intent_schema import IntentClassifyRequest, IntentClassifyResponse


INTENT_HANDLING_MAP = {
    "FAQ_QUESTION": "RAG",
    "REFUND_POLICY": "RAG",
    "REFUND_REQUEST": "HUMAN_HANDOFF",
    "DELIVERY_TRACKING": "RAG",
    "PAYMENT_ISSUE": "HUMAN_HANDOFF",
    "LOGIN_ISSUE": "HUMAN_HANDOFF",
    "HUMAN_HANDOFF": "HUMAN_HANDOFF",
    "SMALL_TALK": "STATIC_RESPONSE",
    "UNKNOWN": "UNKNOWN",
}


def classify_intent(request: IntentClassifyRequest) -> IntentClassifyResponse:
    """
    MVP용 규칙 기반 Intent 분류 함수.

    나중에 다음 방식으로 교체 가능하다.

    1. LLM 기반 Intent 분류
    2. 임베딩 기반 예시 검색 + LLM 분류
    3. LangGraph classify_intent node
    """
    message = request.message.strip().lower()

    if any(keyword in message for keyword in ["상담원", "상담사", "사람", "직원", "연결", "인간"]):
        return _build_result(
            intent_name="HUMAN_HANDOFF",
            confidence=0.95,
            reason="상담원 연결 요청 표현이 포함되어 있습니다.",
        )

    if any(keyword in message for keyword in ["환불해", "환불 해", "취소해", "취소 해", "돈 돌려", "결제 취소"]):
        return _build_result(
            intent_name="REFUND_REQUEST",
            confidence=0.90,
            reason="고객이 실제 환불 또는 결제 취소 처리를 요청했습니다.",
        )

    if any(keyword in message for keyword in ["환불 규정", "환불 정책", "환불 가능", "환불 기간", "환불 조건"]):
        return _build_result(
            intent_name="REFUND_POLICY",
            confidence=0.88,
            reason="환불 정책 또는 환불 조건을 묻는 문의입니다.",
        )

    if any(keyword in message for keyword in ["배송", "택배", "운송장", "도착", "배달"]):
        return _build_result(
            intent_name="DELIVERY_TRACKING",
            confidence=0.82,
            reason="배송 상태 또는 도착일 관련 문의입니다.",
        )

    if any(keyword in message for keyword in ["결제", "카드", "승인", "중복 결제", "입금"]):
        return _build_result(
            intent_name="PAYMENT_ISSUE",
            confidence=0.82,
            reason="결제 관련 문제로 판단됩니다.",
        )

    if any(keyword in message for keyword in ["로그인", "비밀번호", "계정", "아이디"]):
        return _build_result(
            intent_name="LOGIN_ISSUE",
            confidence=0.82,
            reason="로그인 또는 계정 관련 문제로 판단됩니다.",
        )

    if message in {"안녕", "안녕하세요", "하이", "hi", "hello", "너 누구야"}:
        return _build_result(
            intent_name="SMALL_TALK",
            confidence=0.75,
            reason="간단한 인사 또는 잡담으로 판단됩니다.",
        )

    if len(message) < 3:
        return _build_result(
            intent_name="UNKNOWN",
            confidence=0.40,
            reason="메시지가 너무 짧아 의도를 판단하기 어렵습니다.",
        )

    return _build_result(
        intent_name="FAQ_QUESTION",
        confidence=0.65,
        reason="명확한 위험 요청이 아니므로 일반 문의로 분류했습니다.",
    )


def _build_result(
    intent_name: str,
    confidence: float,
    reason: str,
) -> IntentClassifyResponse:
    return IntentClassifyResponse(
        intentName=intent_name,
        confidence=confidence,
        handlingType=INTENT_HANDLING_MAP[intent_name],
        reason=reason,
    )