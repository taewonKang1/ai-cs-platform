import re
from typing import List, Dict, Any
from app.recognizers.base import BaseRecognizer


class NameRecognizer(BaseRecognizer):
    """Korean name recognizer"""

    def __init__(self):
        # Korean name patterns: common surname + 1-3 additional characters
        self.patterns = [
            r"(?<![가-힣])(?:김|이|박|최|정|강|조|윤|장|임|한|오|서|신|권|황|안|송|류|전|홍|고|문|양|손|배|백|허|유|남|심|노|하|성|차|주|우|구|나|민|진|지|엄|채)(?:[가-힣]{1,3})(?![가-힣])",
        ]

        self.exclude_words = {"이것은", "일반적인", "텍스트입니다", "입니다", "것은", "적인"}
        self.entity_type = "NAME"

        # Common Korean surnames for higher confidence
        self.common_surnames = {
            "김", "이", "박", "최", "정", "강", "조", "윤", "장", "임", "한", "오", "서", "신", "권", "황", "안",
            "송", "류", "전", "홍", "고", "문", "양", "손", "배", "백", "허", "유", "남", "심", "노", "하", "성", "차", "주", "우", "구", "나", "민", "진", "지", "엄", "채"
        }

    def recognize(self, text: str, context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Recognize Korean names in text"""
        entities = []
        language = context.get("language", "ko") if context else "ko"

        if language != "ko":
            return entities  # Only support Korean for now

        for pattern in self.patterns:
            for match in re.finditer(pattern, text):
                start = match.start()
                end = match.end()
                value = match.group()

                # Skip if it's a common word or too short/long
                if len(value) < 2 or len(value) > 4 or value in self.exclude_words:
                    continue

                # Higher confidence if starts with common surname
                confidence = 0.6 if value[0] in self.common_surnames else 0.3

                # Check for overlaps
                if not self._has_overlap(entities, start, end):
                    entities.append({
                        "type": self.entity_type,
                        "value": value,
                        "start": start,
                        "end": end,
                        "confidence": confidence,
                        "detector": "NameRecognizer"
                    })

        return entities

    def _has_overlap(self, entities: List[Dict[str, Any]], start: int, end: int) -> bool:
        """Check if the new entity overlaps with existing ones"""
        for entity in entities:
            if max(start, entity["start"]) < min(end, entity["end"]):
                return True
        return False