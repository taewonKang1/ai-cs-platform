# 상담원 연결이 필요한 상황에서 고객에게 보여줄 답변을 만든다.
def build_handoff_answer(intent_name: str) -> str:
    """
    상담원 연결용 기본 답변을 생성한다.
    """
    if intent_name == "REFUND_REQUEST":
        return "환불 접수는 주문 정보와 사용 여부 확인이 필요합니다. 상담원에게 연결해드릴게요."

    if intent_name == "PAYMENT_ISSUE":
        return "결제 문제는 결제 내역 확인이 필요합니다. 상담원에게 연결해드릴게요."

    if intent_name == "LOGIN_ISSUE":
        return "계정 문제는 본인 확인이 필요할 수 있습니다. 상담원에게 연결해드릴게요."

    if intent_name == "HUMAN_HANDOFF":
        return "상담원에게 연결해드릴게요. 잠시만 기다려주세요."

    if intent_name == "UNKNOWN":
        return "현재 질문은 자동 답변이 어렵습니다. 상담원에게 연결해드릴게요."

    return "정확한 안내를 위해 상담원에게 연결해드릴게요."


def build_static_answer(intent_name: str) -> str:
    """
    RAG 검색 없이 바로 반환할 수 있는 정적 답변을 생성한다.
    """
    if intent_name == "SMALL_TALK":
        return "안녕하세요. 고객지원 AI입니다. 궁금한 내용을 입력해주시면 등록된 문서를 기준으로 안내드릴게요."

    return "궁금한 내용을 입력해주시면 확인해드릴게요."