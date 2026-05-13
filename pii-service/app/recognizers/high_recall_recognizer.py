# Detects suspicious high-recall numeric PII candidates in paranoid mode.
import re
from typing import Any, Dict, List

from app.recognizers.base import BaseRecognizer
from app.recognizers.context import ContextRecognizerMixin


class HighRecallRecognizer(ContextRecognizerMixin, BaseRecognizer):
    """Paranoid-mode recognizer for suspicious values that are easy to miss."""

    entity_type = "SENSITIVE_NUMBER"
    stage = "stage4_high_recall_context"

    def __init__(self):
        self.spelled_digit_pattern = re.compile(
            r"[공영일이삼사오육칠팔구빵]{3,}(?:\s+[공영일이삼사오육칠팔구빵]{2,})+"
        )
        self.number_pattern = re.compile(r"(?<!\d)\d{6,16}(?!\d)")
        self.phone_context_keywords = {
            "연락",
            "연락처",
            "전화",
            "전화번호",
            "번호",
            "휴대폰",
            "핸드폰",
        }
        self.sensitive_number_context_keywords = {
            "번호",
            "계좌",
            "송장",
            "주문",
            "회원",
            "고객",
            "인증",
            "비밀번호",
            "비번",
        }
        self.digit_map = {
            "공": "0",
            "영": "0",
            "빵": "0",
            "일": "1",
            "이": "2",
            "삼": "3",
            "사": "4",
            "오": "5",
            "육": "6",
            "칠": "7",
            "팔": "8",
            "구": "9",
        }

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        if not context or not context.get("paranoid"):
            return []

        entities = []
        for match in self.spelled_digit_pattern.finditer(text):
            normalized = self._normalize_spelled_digits(match.group())
            if not normalized:
                continue
            if normalized.startswith("010") and 10 <= len(normalized) <= 11:
                if self._has_context(
                    text,
                    match.start(),
                    match.end(),
                    self.phone_context_keywords,
                    context,
                    chars=18,
                ):
                    entities.append(
                        {
                            "type": "PHONE",
                            "value": match.group(),
                            "start": match.start(),
                            "end": match.end(),
                            "confidence": 0.82,
                            "detector": "paranoid_spelled_phone",
                            "debug_reason": "Korean spelled-out digits looked like a phone number near phone context",
                        }
                    )

        for match in self.number_pattern.finditer(text):
            if self._has_context(
                text,
                match.start(),
                match.end(),
                self.sensitive_number_context_keywords,
                context,
                chars=14,
            ):
                entities.append(
                    {
                        "type": self.entity_type,
                        "value": match.group(),
                        "start": match.start(),
                        "end": match.end(),
                        "confidence": 0.48,
                        "detector": "paranoid_sensitive_number_context",
                        "debug_reason": "numeric identifier appeared near sensitive context",
                    }
                )

        return entities

    def _normalize_spelled_digits(self, value: str) -> str:
        digits = []
        for character in value:
            if character.isspace():
                continue
            digit = self.digit_map.get(character)
            if digit is None:
                return ""
            digits.append(digit)
        return "".join(digits)
