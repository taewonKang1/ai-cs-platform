# Detects credit card numbers using regex and Luhn validation.
import re
from typing import Any, Dict, List

from app.recognizers.base import BaseRecognizer


class CardRecognizer(BaseRecognizer):
    """Credit card number recognizer with Luhn validation"""

    entity_type = "CARD"

    def __init__(self):
        # Card number patterns: 1234-5678-9012-3456, 1234567890123456
        self.pattern = r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b"
        self.compiled_pattern = re.compile(self.pattern)

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities = []

        matches = self.compiled_pattern.finditer(text)
        for match in matches:
            value = match.group()
            normalized = self._normalize_card(value)

            if self._is_valid_card(normalized):
                entities.append(
                    {
                        "type": self.entity_type,
                        "value": value,
                        "start": match.start(),
                        "end": match.end(),
                        "confidence": 0.95,
                        "detector": "regex_luhn",
                    }
                )

        return entities

    def _normalize_card(self, card: str) -> str:
        """Normalize card number by removing separators"""
        return re.sub(r"[- ]", "", card)

    def _is_valid_card(self, card: str) -> bool:
        """Validate card number using Luhn algorithm"""
        if len(card) != 16:
            return False

        if not card.isdigit():
            return False

        # Luhn algorithm
        def luhn_checksum(card_num: str) -> bool:
            def digits_of(n):
                return [int(d) for d in str(n)]

            digits = digits_of(card_num)
            odd_digits = digits[-1::-2]
            even_digits = digits[-2::-2]
            checksum = sum(odd_digits)

            for d in even_digits:
                checksum += sum(digits_of(d * 2))

            return checksum % 10 == 0

        return luhn_checksum(card)
