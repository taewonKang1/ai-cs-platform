# Detects commerce identifiers such as tracking numbers, order IDs, member IDs, Kakao IDs, and delivery secrets.
import re
from typing import Any, Dict, Iterable, List

from app.dictionaries.korean_pii import (
    COURIER_NAMES,
    DELIVERY_SECRET_CONTEXT_KEYWORDS,
    KAKAO_CONTEXT_KEYWORDS,
    MEMBER_CONTEXT_KEYWORDS,
    ORDER_CONTEXT_KEYWORDS,
    TRACKING_CONTEXT_KEYWORDS,
)
from app.recognizers.base import BaseRecognizer
from app.recognizers.context import ContextRecognizerMixin


class TrackingNoRecognizer(ContextRecognizerMixin, BaseRecognizer):
    """Courier tracking number recognizer using courier/waybill context."""

    entity_type = "TRACKING_NO"
    stage = "stage2_korean_domain_dictionary"

    def __init__(self):
        self.pattern = re.compile(r"(?<!\d)\d{10,14}(?!\d)")
        self.courier_pattern = re.compile(
            "|".join(sorted(map(re.escape, COURIER_NAMES), key=len, reverse=True))
        )

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities: List[Dict[str, Any]] = []
        paranoid = bool(context.get("paranoid")) if context else False
        for match in self.pattern.finditer(text):
            has_context = self._has_context(
                text, match.start(), match.end(), TRACKING_CONTEXT_KEYWORDS, context
            )
            has_courier = bool(
                self.courier_pattern.search(
                    text[max(0, match.start() - 20) : match.end() + 20]
                )
            )
            if not (has_context or has_courier or paranoid):
                continue
            confidence = 0.9 if has_context or has_courier else 0.52
            self._add_entity(
                entities,
                match.group(),
                match.start(),
                match.end(),
                confidence,
                "tracking_regex_context",
                "10-14 digit number appeared near courier/tracking context",
            )
        return entities


class LabeledIdentifierRecognizer(ContextRecognizerMixin, BaseRecognizer):
    stage = "stage2_korean_domain_dictionary"
    detector_name = "labeled_identifier_context"

    def __init__(self, entity_type: str, keywords: Iterable[str], pattern: str):
        self.entity_type = entity_type
        keyword_pattern = "|".join(
            sorted(map(re.escape, keywords), key=len, reverse=True)
        )
        self.pattern = re.compile(
            rf"(?P<label>{keyword_pattern})\s*(?:은|는|이|가|:|=|#)?\s*(?P<value>{pattern})",
            re.I,
        )

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities: List[Dict[str, Any]] = []
        for match in self.pattern.finditer(text):
            self._add_entity(
                entities,
                match.group("value"),
                match.start("value"),
                match.end("value"),
                0.9,
                self.detector_name,
                "identifier followed a sensitive label",
            )
        return entities


class OrderIdRecognizer(LabeledIdentifierRecognizer):
    def __init__(self):
        super().__init__(
            "ORDER_ID", ORDER_CONTEXT_KEYWORDS, r"[A-Z0-9][A-Z0-9._-]{5,31}"
        )


class MemberIdRecognizer(LabeledIdentifierRecognizer):
    def __init__(self):
        super().__init__(
            "MEMBER_ID", MEMBER_CONTEXT_KEYWORDS, r"[A-Z0-9][A-Z0-9._-]{3,31}"
        )


class KakaoIdRecognizer(LabeledIdentifierRecognizer):
    def __init__(self):
        super().__init__("KAKAO_ID", KAKAO_CONTEXT_KEYWORDS, r"[A-Z][A-Z0-9._-]{3,19}")


class DeliverySecretRecognizer(ContextRecognizerMixin, BaseRecognizer):
    """Shared entrance or door password recognizer."""

    entity_type = "DELIVERY_SECRET"
    stage = "stage4_high_recall_context"

    def __init__(self):
        keyword_pattern = "|".join(
            sorted(
                map(re.escape, DELIVERY_SECRET_CONTEXT_KEYWORDS), key=len, reverse=True
            )
        )
        self.pattern = re.compile(
            rf"(?P<label>{keyword_pattern})\s*(?:은|는|이|가|:|=)?\s*"
            r"(?P<value>#?\d{3,8}\*?|[0-9]{2,4}\s*[#*]\s*[0-9]{2,4})"
        )

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities: List[Dict[str, Any]] = []
        for match in self.pattern.finditer(text):
            self._add_entity(
                entities,
                match.group("value"),
                match.start("value"),
                match.end("value"),
                0.93,
                "delivery_secret_context",
                "door/shared-entrance password followed a secret label",
            )
        return entities
