# Detects Korean business numbers, passport numbers, and driver's license numbers.
import re
from typing import Any, Dict, List

from app.recognizers.base import BaseRecognizer
from app.recognizers.context import ContextRecognizerMixin


class BusinessNoRecognizer(ContextRecognizerMixin, BaseRecognizer):
    """Korean business registration number recognizer with checksum."""

    entity_type = "BUSINESS_NO"
    stage = "stage1_strong_pattern"

    def __init__(self):
        self.pattern = re.compile(r"(?<!\d)\d{3}[-\s]?\d{2}[-\s]?\d{5}(?!\d)")
        self.context_keywords = {
            "사업자등록번호",
            "사업자 번호",
            "사업자번호",
            "사업자",
            "세금계산서",
            "현금영수증",
        }

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities: List[Dict[str, Any]] = []
        for match in self.pattern.finditer(text):
            value = match.group()
            normalized = re.sub(r"\D", "", value)
            if not self._is_valid_business_no(normalized):
                continue
            has_context = self._has_context(
                text, match.start(), match.end(), self.context_keywords, context
            )
            self._add_entity(
                entities,
                value,
                match.start(),
                match.end(),
                0.98 if has_context else 0.9,
                "regex_checksum",
                "10-digit business registration number passed checksum",
            )
        return entities

    def _is_valid_business_no(self, value: str) -> bool:
        if len(value) != 10 or not value.isdigit():
            return False
        weights = [1, 3, 7, 1, 3, 7, 1, 3, 5]
        checksum = sum(
            int(value[index]) * weight for index, weight in enumerate(weights)
        )
        checksum += (int(value[8]) * 5) // 10
        check_digit = (10 - (checksum % 10)) % 10
        return check_digit == int(value[9])


class PassportRecognizer(ContextRecognizerMixin, BaseRecognizer):
    """South Korean passport number recognizer."""

    entity_type = "PASSPORT"
    stage = "stage1_strong_pattern"

    def __init__(self):
        self.pattern = re.compile(r"(?<![A-Z0-9])[MSROD]\d{8}(?![A-Z0-9])", re.I)
        self.context_keywords = {"여권", "여권번호", "passport"}

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities: List[Dict[str, Any]] = []
        for match in self.pattern.finditer(text):
            has_context = self._has_context(
                text, match.start(), match.end(), self.context_keywords, context
            )
            self._add_entity(
                entities,
                match.group(),
                match.start(),
                match.end(),
                0.9 if has_context else 0.66,
                "passport_regex_context",
                "passport-format identifier matched",
            )
        return entities


class DriverLicenseRecognizer(ContextRecognizerMixin, BaseRecognizer):
    """Korean driver's license number recognizer."""

    entity_type = "DRIVER_LICENSE"
    stage = "stage1_strong_pattern"

    def __init__(self):
        self.pattern = re.compile(r"(?<!\d)\d{2}[-\s]\d{2}[-\s]\d{6}[-\s]\d{2}(?!\d)")
        self.context_keywords = {
            "운전면허",
            "면허번호",
            "운전면허번호",
            "driver license",
        }

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities: List[Dict[str, Any]] = []
        for match in self.pattern.finditer(text):
            has_context = self._has_context(
                text, match.start(), match.end(), self.context_keywords, context
            )
            self._add_entity(
                entities,
                match.group(),
                match.start(),
                match.end(),
                0.88 if has_context else 0.62,
                "driver_license_regex_context",
                "driver-license-format digit group matched",
            )
        return entities
