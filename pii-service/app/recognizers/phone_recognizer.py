# Detects Korean phone numbers using mobile, landline, and international patterns.
import re
from typing import Any, Dict, List

from app.recognizers.base import BaseRecognizer


class PhoneRecognizer(BaseRecognizer):
    """Korean phone number recognizer"""

    entity_type = "PHONE"

    def __init__(self):
        # Korean phone number patterns
        self.patterns = [
            # Mobile: 010-1234-5678, 010 1234 5678, 01012345678
            r"(?<!\d)010[-\s]?\d{4}[-\s]?\d{4}(?!\d)",
            # Landline: 02-123-4567, 031-123-4567, etc.
            r"(?<!\d)0[2-7][0-9]?[-\s]?\d{3,4}[-\s]?\d{4}(?!\d)",
            # International format: +82-10-1234-5678
            r"(?<!\d)\+82[-\s]?10[-\s]?\d{4}[-\s]?\d{4}(?!\d)",
        ]
        self.compiled_patterns = [re.compile(p) for p in self.patterns]

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities = []

        for pattern in self.compiled_patterns:
            matches = pattern.finditer(text)
            for match in matches:
                value = match.group()
                # Normalize phone number for validation
                normalized = self._normalize_phone(value)

                if self._is_valid_phone(normalized):
                    entities.append(
                        {
                            "type": self.entity_type,
                            "value": value,
                            "start": match.start(),
                            "end": match.end(),
                            "confidence": 0.99,
                            "detector": "regex",
                        }
                    )

        return entities

    def _normalize_phone(self, phone: str) -> str:
        """Normalize phone number by removing separators"""
        return re.sub(r"[-\s]", "", phone)

    def _is_valid_phone(self, phone: str) -> bool:
        """Basic validation for Korean phone numbers"""
        # Remove +82 prefix if present
        if phone.startswith("+82"):
            phone = phone[3:]

        # Mobile numbers: 010xxxxxxxx
        if phone.startswith("010") and len(phone) == 11:
            return True

        # Landline numbers: 0x(x)xxxxxxx
        if phone.startswith("0") and 9 <= len(phone) <= 11:
            return True

        return False
