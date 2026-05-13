# Detects bank names and account numbers using financial dictionaries and context.
import re
from functools import lru_cache
from typing import Any, Dict, List

from app.dictionaries.korean_pii import BANK_CONTEXT_KEYWORDS, BANK_NAMES
from app.recognizers.base import BaseRecognizer
from app.recognizers.context import ContextRecognizerMixin


@lru_cache(maxsize=1)
def bank_name_pattern() -> re.Pattern:
    return re.compile(
        "|".join(sorted(map(re.escape, BANK_NAMES), key=len, reverse=True))
    )


class BankRecognizer(ContextRecognizerMixin, BaseRecognizer):
    """Bank name recognizer, only accepted near money/account context."""

    entity_type = "BANK"
    stage = "stage2_korean_domain_dictionary"

    def __init__(self):
        self.pattern = bank_name_pattern()

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities: List[Dict[str, Any]] = []
        for match in self.pattern.finditer(text):
            has_context = self._has_context(
                text, match.start(), match.end(), BANK_CONTEXT_KEYWORDS, context
            )
            if not has_context:
                continue
            self._add_entity(
                entities,
                match.group(),
                match.start(),
                match.end(),
                0.84,
                "bank_dictionary_context",
                "bank name appeared near account/payment context",
            )
        return entities


class AccountRecognizer(ContextRecognizerMixin, BaseRecognizer):
    """Korean bank account number recognizer using account/bank context."""

    entity_type = "ACCOUNT"
    stage = "stage1_strong_pattern"

    def __init__(self):
        self.pattern = re.compile(r"(?<!\d)\d{2,6}(?:[-\s]\d{2,6}){1,4}(?!\d)")
        self.bank_pattern = bank_name_pattern()

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities: List[Dict[str, Any]] = []
        paranoid = bool(context.get("paranoid")) if context else False
        for match in self.pattern.finditer(text):
            value = match.group()
            normalized = re.sub(r"\D", "", value)
            if not (10 <= len(normalized) <= 16):
                continue
            if len(normalized) == 13 and self._looks_like_rrn_context(
                text, match.start()
            ):
                continue

            has_context = self._has_context(
                text, match.start(), match.end(), BANK_CONTEXT_KEYWORDS, context
            )
            has_bank = bool(
                self.bank_pattern.search(
                    text[max(0, match.start() - 20) : match.end() + 20]
                )
            )
            if not (has_context or has_bank or paranoid):
                continue

            confidence = 0.92 if has_bank else 0.86 if has_context else 0.56
            self._add_entity(
                entities,
                value,
                match.start(),
                match.end(),
                confidence,
                "account_regex_context",
                "digit group matched account length near bank/account context",
            )
        return entities

    def _looks_like_rrn_context(self, text: str, start: int) -> bool:
        left = text[max(0, start - 12) : start]
        return any(keyword in left for keyword in ("주민", "주민등록", "주민번호"))
