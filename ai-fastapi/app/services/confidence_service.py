# 답변의 confidence를 계산하는 파일
def calculate_answer_confidence(
    *,
    intent_confidence: float,
    retrieval_score: float,
    source_count: int,
) -> float:
    """
    MVP용 답변 confidence 계산.

    주의:
    retrieval_score는 Chroma distance 기반 변환값이라
    그대로 답변 신뢰도로 쓰기 어렵다.

    따라서 다음 요소를 함께 반영한다.

    1. Intent 분류 confidence
    2. 검색 결과 존재 여부
    3. 검색 source 개수
    4. retrieval score
    """
    if source_count <= 0:
        return 0.30

    # 검색 결과가 있으면 문서 근거가 있다는 뜻
    base = 0.60

    # Intent가 명확할수록 신뢰도 상승
    intent_part = intent_confidence * 0.25

    # retrieval_score는 아직 MVP용 참고 점수이므로 낮은 비중만 반영
    retrieval_part = retrieval_score * 0.15

    return round(min(0.95, base + intent_part + retrieval_part), 4)


def get_max_retrieval_score(search_results: list[dict]) -> float:
    """
    검색 결과에서 가장 높은 source score를 가져온다.
    """
    return max(
        (item.get("score", 0.0) for item in search_results),
        default=0.0,
    )