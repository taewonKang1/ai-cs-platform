import re
from typing import List, Dict, Any
from app.recognizers.base import BaseRecognizer


class AddressRecognizer(BaseRecognizer):
    """Korean address recognizer"""

    def __init__(self):
        # Korean address patterns
        self.patterns = [
            # Full address: 시/도 + 시/군/구 + 동/면/읍 + 번지
            r"(?:서울특별시|부산광역시|대구광역시|인천광역시|광주광역시|대전광역시|울산광역시|세종특별자치시|경기도|강원도|충청북도|충청남도|전라북도|전라남도|경상북도|경상남도|제주특별자치도)\s*[가-힣]+(?:시|군|구)\s*[가-힣]+(?:동|면|읍|리)\s*\d*",
            # Simple address: 시/군/구 + 동/면/읍
            r"[가-힣]+(?:시|군|구)\s*[가-힣]+(?:동|면|읍|리)(?:\s*\d*)?",
            # Postal code + address
            r"\d{5}\s*(?:서울특별시|부산광역시|대구광역시|인천광역시|광주광역시|대전광역시|울산광역시|세종특별자치시|경기도|강원도|충청북도|충청남도|전라북도|전라남도|경상북도|경상남도|제주특별자치도).*",
        ]
        self.entity_type = "ADDRESS"

    def recognize(self, text: str, context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Recognize Korean addresses in text"""
        entities = []
        language = context.get("language", "ko") if context else "ko"

        if language != "ko":
            return entities  # Only support Korean for now

        for pattern in self.patterns:
            for match in re.finditer(pattern, text):
                start = match.start()
                end = match.end()
                value = match.group()

                # Check for overlaps
                if not self._has_overlap(entities, start, end):
                    entities.append({
                        "type": self.entity_type,
                        "value": value,
                        "start": start,
                        "end": end,
                        "confidence": 0.8,  # Medium confidence for regex-based
                        "detector": "AddressRecognizer"
                    })

        return entities

    def _has_overlap(self, entities: List[Dict[str, Any]], start: int, end: int) -> bool:
        """Check if the new entity overlaps with existing ones"""
        for entity in entities:
            if max(start, entity["start"]) < min(end, entity["end"]):
                return True
        return False