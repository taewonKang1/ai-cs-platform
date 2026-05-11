import re
from typing import Any, Dict, List

from app.nlp.korean_context import KoreanContextAnalyzer, get_korean_context_analyzer
from app.recognizers.base import BaseRecognizer


class NameRecognizer(BaseRecognizer):
    """Context-aware Korean name recognizer."""

    entity_type = "NAME"

    def __init__(self):
        self.common_surnames = {
            "김",
            "이",
            "박",
            "최",
            "정",
            "강",
            "조",
            "윤",
            "장",
            "임",
            "한",
            "오",
            "서",
            "신",
            "권",
            "황",
            "안",
            "송",
            "류",
            "전",
            "홍",
            "고",
            "문",
            "양",
            "손",
            "배",
            "백",
            "허",
            "유",
            "남",
            "심",
            "노",
            "하",
            "성",
            "차",
            "주",
            "우",
            "구",
            "나",
            "민",
            "진",
            "지",
            "엄",
            "채",
            "원",
            "천",
            "방",
            "공",
            "현",
            "함",
            "변",
            "염",
            "여",
            "추",
            "도",
            "소",
            "석",
            "선",
            "설",
            "마",
            "길",
            "연",
            "위",
            "표",
            "명",
            "기",
            "반",
            "라",
            "왕",
            "금",
            "옥",
            "육",
            "인",
            "맹",
            "제",
            "모",
            "탁",
            "국",
            "어",
        }
        self.compound_surnames = {
            "남궁",
            "황보",
            "제갈",
            "사공",
            "선우",
            "서문",
            "독고",
            "동방",
            "어금",
        }
        surname_pattern = "|".join(
            sorted(self.compound_surnames | self.common_surnames, key=len, reverse=True)
        )
        self.generic_name_pattern = re.compile(
            rf"(?<![가-힣])(?:{surname_pattern})[가-힣]{{1,3}}"
            r"(?=\s*(?:님|씨|입니다|이에요|예요)|[^가-힣]|$)"
        )
        self.context_name_pattern = re.compile(
            r"(?P<label>이름|성명|성함|고객명|수령인|받는\s*분|주문자|예금주|담당자|문의자|예약자|신청자|회원명)"
            r"\s*(?:은|는|이|가|:|=)?\s*(?P<name>[가-힣]{2,5})"
            r"(?=\s|님|씨|입니다|이에요|예요|이고|,|\.|$)"
        )

        self.positive_left_context = {
            "이름",
            "성명",
            "성함",
            "고객명",
            "수령인",
            "받는분",
            "받는 분",
            "주문자",
            "예금주",
            "담당자",
            "문의자",
            "예약자",
            "신청자",
            "회원명",
            "고객",
            "제이름",
            "저는",
            "나는",
            "제가",
            "내가",
        }
        self.positive_right_context = {
            "님",
            "씨",
            "고객님",
            "님이",
            "님께",
            "님께서",
            "님에게",
            "님으로",
            "님입니다",
            "입니다",
            "이에요",
            "예요",
        }
        self.negative_context = {
            "상품명",
            "제품명",
            "모델명",
            "주문번호",
            "송장번호",
            "운송장",
            "주소",
            "배송지",
            "지역",
            "매장",
            "회사",
            "브랜드",
            "카테고리",
            "옵션",
            "색상",
            "카드",
            "은행",
            "계좌",
            "전화번호",
            "연락처",
            "센터",
            "고객센터",
        }
        self.exclude_words = {
            "이름",
            "이름은",
            "성명",
            "성함",
            "고객",
            "고객님",
            "고객센터",
            "주문자",
            "문의자",
            "수령인",
            "이것은",
            "이것",
            "이건",
            "이거",
            "이런",
            "이번",
            "이전",
            "이후",
            "이상",
            "이하",
            "이미",
            "정말",
            "정상",
            "정보",
            "정책",
            "정리",
            "최종",
            "최근",
            "변경",
            "방법",
            "강남",
            "강북",
            "강서",
            "강동",
            "주소",
            "배송",
            "상품",
            "제품",
            "주문",
            "결제",
            "환불",
            "취소",
            "문의",
            "확인",
            "연락",
            "서울",
            "부산",
            "대구",
            "인천",
            "광주",
            "대전",
            "울산",
            "세종",
            "경기",
            "강원",
            "충북",
            "충남",
            "전북",
            "전남",
            "경북",
            "경남",
            "제주",
        }
        self.exclude_prefixes = {
            "연락",
            "전화",
            "주소",
            "배송",
            "상품",
            "제품",
            "주문",
            "결제",
            "환불",
            "취소",
            "문의",
            "확인",
            "고객센터",
        }
        self.non_name_suffixes = (
            "시",
            "군",
            "구",
            "동",
            "읍",
            "면",
            "리",
            "로",
            "길",
            "도",
            "층",
            "호",
            "센터",
            "회사",
            "은행",
            "카드",
            "병원",
            "학교",
            "마트",
            "스토어",
            "택배",
            "번호",
            "주소",
            "상품",
            "제품",
            "문의",
            "주문",
            "결제",
        )
        self.nlp = None

    def recognize(
        self, text: str, context: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """Recognize Korean names in text"""
        entities = []
        language = context.get("language", "ko") if context else "ko"

        if language != "ko":
            return entities

        nlp = self._get_nlp(context)

        for match in self.context_name_pattern.finditer(text):
            start = match.start("name")
            end = match.end("name")
            value = match.group("name")
            self._add_if_name(
                entities, text, value, start, end, nlp, context_boost=0.35
            )

        for match in self.generic_name_pattern.finditer(text):
            start = match.start()
            end = match.end()
            value = match.group()
            value, start, end = self._strip_honorific(value, start, end)
            self._add_if_name(entities, text, value, start, end, nlp)

        return entities

    def _strip_honorific(
        self, value: str, start: int, end: int
    ) -> tuple[str, int, int]:
        for suffix in ("고객님", "님", "씨"):
            if value.endswith(suffix):
                return value[: -len(suffix)], start, end - len(suffix)
        return value, start, end

    def _add_if_name(
        self,
        entities: List[Dict[str, Any]],
        text: str,
        value: str,
        start: int,
        end: int,
        nlp: KoreanContextAnalyzer,
        context_boost: float = 0.0,
    ) -> None:
        if self._has_overlap(entities, start, end):
            return

        confidence = self._score_name_candidate(
            text, value, start, end, nlp, context_boost
        )
        if confidence < 0.72:
            return

        entities.append(
            {
                "type": self.entity_type,
                "value": value,
                "start": start,
                "end": end,
                "confidence": confidence,
                "detector": "NameRecognizer",
            }
        )

    def _score_name_candidate(
        self,
        text: str,
        value: str,
        start: int,
        end: int,
        nlp: KoreanContextAnalyzer,
        context_boost: float,
    ) -> float:
        compact_value = re.sub(r"\s+", "", value)
        if len(compact_value) < 2 or len(compact_value) > 5:
            return 0.0
        if compact_value in self.exclude_words:
            return 0.0
        if any(compact_value.startswith(prefix) for prefix in self.exclude_prefixes):
            return 0.0
        if any(compact_value.endswith(suffix) for suffix in self.non_name_suffixes):
            return 0.0

        score = 0.25 + context_boost
        known_surname = self._starts_with_known_surname(compact_value)
        if known_surname:
            score += 0.18
        if len(compact_value) in (3, 4):
            score += 0.05
        if nlp.is_noun_like(compact_value):
            score += 0.08

        has_left_context = nlp.has_left_keyword(
            text, start, self.positive_left_context, chars=18
        )
        has_right_context = nlp.has_right_keyword(
            text, end, self.positive_right_context, chars=10
        )
        if has_left_context:
            score += 0.28
        if has_right_context:
            score += 0.32

        if not known_surname and not has_right_context:
            score -= 0.35
        if len(compact_value) == 2 and not (
            has_left_context or has_right_context or context_boost
        ):
            score -= 0.25
        if self._has_adjacent_negative_context(text, start, end, nlp):
            score -= 0.45

        return min(max(score, 0.0), 0.99)

    def _starts_with_known_surname(self, value: str) -> bool:
        return any(value.startswith(surname) for surname in self.compound_surnames) or (
            value[0] in self.common_surnames
        )

    def _get_nlp(self, context: Dict[str, Any] = None) -> KoreanContextAnalyzer:
        if context:
            analyzer = context.get("korean_nlp")
            if isinstance(analyzer, KoreanContextAnalyzer):
                return analyzer
        if self.nlp is None:
            self.nlp = get_korean_context_analyzer()
        return self.nlp

    def _has_adjacent_negative_context(
        self, text: str, start: int, end: int, nlp: KoreanContextAnalyzer
    ) -> bool:
        left, right = nlp.surrounding_text(text, start, end, chars=12)
        compact_left = re.sub(r"\s+", "", left)
        compact_right = re.sub(r"\s+", "", right)
        return any(
            compact_left.endswith(keyword) or compact_right.startswith(keyword)
            for keyword in self.negative_context
        )

    def _has_overlap(
        self, entities: List[Dict[str, Any]], start: int, end: int
    ) -> bool:
        """Check if the new entity overlaps with existing ones"""
        for entity in entities:
            if max(start, entity["start"]) < min(end, entity["end"]):
                return True
        return False
