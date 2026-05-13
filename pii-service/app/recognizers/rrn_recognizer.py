# Detects Korean resident registration numbers using regex and checksum validation.
import re
from typing import Any, Dict, List

from app.recognizers.base import BaseRecognizer


class RRNRecognizer(BaseRecognizer):
    """Korean Resident Registration Number recognizer"""

    entity_type = "RRN"

    def __init__(self):
        # RRN patterns: 950101-1234567, 950101 1234567, 9501011234567
        self.pattern = r"\b\d{6}[- ]?\d{7}\b"
        self.compiled_pattern = re.compile(self.pattern)

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities = []

        matches = self.compiled_pattern.finditer(text)
        for match in matches:
            value = match.group()
            normalized = self._normalize_rrn(value)

            if self._is_valid_rrn(normalized):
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

    def _normalize_rrn(self, rrn: str) -> str:
        """Normalize RRN by removing separators"""
        return re.sub(r"[- ]", "", rrn)

    def _is_valid_rrn(self, rrn: str) -> bool:
        """Validate Korean RRN format and checksum"""
        if len(rrn) != 13:
            return False

        if not rrn.isdigit():
            return False

        # Basic format check: YYMMDD-XXXXXXX
        try:
            year = int(rrn[0:2])
            month = int(rrn[2:4])
            day = int(rrn[4:6])

            if not (1 <= month <= 12):
                return False

            if not (1 <= day <= 31):
                return False

            # Gender digit (7th digit) should be 1-4
            gender = int(rrn[6])
            if gender not in [1, 2, 3, 4]:
                return False

        except ValueError:
            return False

        # Checksum validation (simplified)
        return self._validate_checksum(rrn)

    def _validate_checksum(self, rrn: str) -> bool:
        """Validate RRN checksum"""
        weights = [2, 3, 4, 5, 6, 7, 8, 9, 2, 3, 4, 5]
        total = 0

        for i in range(12):
            total += int(rrn[i]) * weights[i]

        checksum = (11 - (total % 11)) % 10

        return checksum == int(rrn[12])
