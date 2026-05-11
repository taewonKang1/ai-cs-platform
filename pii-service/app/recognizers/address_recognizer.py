import re
from typing import Any, Dict, List

from app.nlp.korean_context import KoreanContextAnalyzer, get_korean_context_analyzer
from app.recognizers.base import BaseRecognizer


class AddressRecognizer(BaseRecognizer):
    """Context-aware Korean address recognizer."""

    entity_type = "ADDRESS"

    def __init__(self):
        regions = (
            "서울특별시|서울|부산광역시|부산|대구광역시|대구|인천광역시|인천|광주광역시|광주|"
            "대전광역시|대전|울산광역시|울산|세종특별자치시|세종|경기도|경기|강원특별자치도|강원도|강원|"
            "충청북도|충북|충청남도|충남|전북특별자치도|전라북도|전북|전라남도|전남|"
            "경상북도|경북|경상남도|경남|제주특별자치도|제주도|제주"
        )
        number = r"\d+(?:-\d+)?(?:번지)?"
        detail = r"(?:\s*,?\s*(?:[A-Za-z]?\d+(?:동|호|층)|[가-힣A-Za-z0-9-]+(?:아파트|빌라|오피스텔)))?"
        self.patterns = [
            re.compile(
                rf"(?<![가-힣])(?:{regions})\s+[가-힣]+(?:시|군|구)\s+"
                rf"[가-힣0-9]+(?:동|읍|면|리)\s*(?:{number})?{detail}"
            ),
            re.compile(
                rf"(?<![가-힣])[가-힣]+(?:시|군|구)\s+"
                rf"[가-힣0-9]+(?:동|읍|면|리)\s*(?:{number})?{detail}"
            ),
            re.compile(
                rf"(?<![가-힣])(?:{regions})?\s*(?:[가-힣]+(?:시|군|구)\s+)?"
                rf"[가-힣0-9]+(?:로|길)\s*{number}{detail}"
            ),
            re.compile(rf"\b\d{{5}}\s+(?:{regions})\s+[^.?!\n]{{4,80}}"),
        ]
        self.context_keywords = {
            "주소",
            "배송지",
            "수령지",
            "반품지",
            "방문지",
            "도착지",
            "거주지",
            "주소는",
            "주소:",
        }
        self.nlp = None

    def recognize(
        self, text: str, context: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """Recognize Korean addresses in text"""
        entities = []
        language = context.get("language", "ko") if context else "ko"

        if language != "ko":
            return entities

        nlp = self._get_nlp(context)

        for pattern in self.patterns:
            for match in pattern.finditer(text):
                start = match.start()
                end = match.end()
                value = match.group().strip(" ,")
                start += len(match.group()) - len(match.group().lstrip(" ,"))
                end = start + len(value)

                if len(value) < 5:
                    continue

                confidence = 0.82
                if re.search(r"\d", value):
                    confidence += 0.08
                if nlp.has_keyword(text, start, end, self.context_keywords, chars=16):
                    confidence += 0.06

                if not self._has_overlap(entities, start, end):
                    entities.append(
                        {
                            "type": self.entity_type,
                            "value": value,
                            "start": start,
                            "end": end,
                            "confidence": min(confidence, 0.96),
                            "detector": "AddressRecognizer",
                        }
                    )

        return entities

    def _get_nlp(self, context: Dict[str, Any] = None) -> KoreanContextAnalyzer:
        if context:
            analyzer = context.get("korean_nlp")
            if isinstance(analyzer, KoreanContextAnalyzer):
                return analyzer
        if self.nlp is None:
            self.nlp = get_korean_context_analyzer()
        return self.nlp

    def _has_overlap(
        self, entities: List[Dict[str, Any]], start: int, end: int
    ) -> bool:
        """Check if the new entity overlaps with existing ones"""
        for entity in entities:
            if max(start, entity["start"]) < min(end, entity["end"]):
                return True
        return False
