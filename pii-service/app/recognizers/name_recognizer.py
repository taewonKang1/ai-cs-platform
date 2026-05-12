import re
from functools import lru_cache
from typing import Any, Dict, List

from app.dictionaries.korean_names import (
    COMMON_KOREAN_SURNAMES,
    COMPOUND_KOREAN_SURNAMES,
    HONORIFIC_SUFFIXES,
    KOREAN_DIGIT_WORDS,
    NAME_EXCLUDE_PREFIXES,
    NAME_EXCLUDE_WORDS,
    NAME_LABELS,
    NAME_NEGATIVE_CONTEXT,
    NAME_POSITIVE_LEFT_CONTEXT,
    NAME_POSITIVE_RIGHT_CONTEXT,
    NON_NAME_SUFFIXES,
)
from app.nlp.korean_context import KoreanContextAnalyzer, get_korean_context_analyzer
from app.recognizers.base import BaseRecognizer


@lru_cache(maxsize=1)
def surname_pattern() -> str:
    surnames = COMPOUND_KOREAN_SURNAMES | COMMON_KOREAN_SURNAMES
    return "|".join(sorted(surnames, key=len, reverse=True))


@lru_cache(maxsize=1)
def name_label_pattern() -> str:
    return "|".join(sorted(NAME_LABELS, key=len, reverse=True))


class NameRecognizer(BaseRecognizer):
    """Context-aware Korean name recognizer."""

    entity_type = "NAME"

    def __init__(self):
        self.generic_name_pattern = re.compile(
            rf"(?<![가-힣])(?:{surname_pattern()})[가-힣]{{1,3}}"
            r"(?=\s*(?:님|씨|입니다|이에요|예요)|[^가-힣]|$)"
        )
        self.context_name_pattern = re.compile(
            rf"(?P<label>{name_label_pattern()})"
            r"\s*(?:은|는|이|가|:|=)?\s*(?P<name>[가-힣]{2,5})"
            r"(?=\s|님|씨|입니다|이에요|예요|이고|,|\.|$)"
        )
        self.nlp = None

    def recognize(
        self, text: str, context: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        if self._language(context) != "ko":
            return []

        entities: List[Dict[str, Any]] = []
        nlp = self._get_nlp(context)
        self._recognize_labeled_names(text, nlp, entities)
        self._recognize_surname_names(text, nlp, entities)
        return entities

    def _recognize_labeled_names(
        self, text: str, nlp: KoreanContextAnalyzer, entities: List[Dict[str, Any]]
    ) -> None:
        for match in self.context_name_pattern.finditer(text):
            self._add_if_name(
                entities,
                text,
                match.group("name"),
                match.start("name"),
                match.end("name"),
                nlp,
                context_boost=0.35,
            )

    def _recognize_surname_names(
        self, text: str, nlp: KoreanContextAnalyzer, entities: List[Dict[str, Any]]
    ) -> None:
        for match in self.generic_name_pattern.finditer(text):
            value, start, end = self._strip_honorific(
                match.group(), match.start(), match.end()
            )
            self._add_if_name(entities, text, value, start, end, nlp)

    def _strip_honorific(
        self, value: str, start: int, end: int
    ) -> tuple[str, int, int]:
        for suffix in HONORIFIC_SUFFIXES:
            if value.endswith(suffix):
                return value[: -len(suffix)], start, end - len(suffix)
        return value, start, end

    def _add_if_name(
        self,
        entities: List[Dict[str, Any]],
        text: str,
        value: str,
        start: int,
        end: int,
        nlp: KoreanContextAnalyzer,
        context_boost: float = 0.0,
    ) -> None:
        if self._has_overlap(entities, start, end):
            return

        confidence = self._score_name_candidate(
            text, value, start, end, nlp, context_boost
        )
        if confidence < 0.72:
            return

        entities.append(
            {
                "type": self.entity_type,
                "value": value,
                "start": start,
                "end": end,
                "confidence": confidence,
                "detector": "NameRecognizer",
            }
        )

    def _score_name_candidate(
        self,
        text: str,
        value: str,
        start: int,
        end: int,
        nlp: KoreanContextAnalyzer,
        context_boost: float,
    ) -> float:
        compact_value = re.sub(r"\s+", "", value)
        if not self._is_valid_candidate_shape(compact_value):
            return 0.0

        score = 0.25 + context_boost
        known_surname = self._starts_with_known_surname(compact_value)
        if known_surname:
            score += 0.18
        if len(compact_value) in (3, 4):
            score += 0.05
        if nlp.is_noun_like(compact_value):
            score += 0.08

        has_left_context = nlp.has_left_keyword(
            text, start, NAME_POSITIVE_LEFT_CONTEXT, chars=18
        )
        has_right_context = nlp.has_right_keyword(
            text, end, NAME_POSITIVE_RIGHT_CONTEXT, chars=10
        )
        score += self._context_score_adjustment(
            compact_value,
            text,
            start,
            end,
            nlp,
            known_surname,
            has_left_context,
            has_right_context,
            context_boost,
        )
        return min(max(score, 0.0), 0.99)

    def _is_valid_candidate_shape(self, value: str) -> bool:
        if len(value) < 2 or len(value) > 5:
            return False
        if value in NAME_EXCLUDE_WORDS:
            return False
        if all(character in KOREAN_DIGIT_WORDS for character in value):
            return False
        if any(value.startswith(prefix) for prefix in NAME_EXCLUDE_PREFIXES):
            return False
        return not any(value.endswith(suffix) for suffix in NON_NAME_SUFFIXES)

    def _context_score_adjustment(
        self,
        value: str,
        text: str,
        start: int,
        end: int,
        nlp: KoreanContextAnalyzer,
        known_surname: bool,
        has_left_context: bool,
        has_right_context: bool,
        context_boost: float,
    ) -> float:
        score = 0.0
        if has_left_context:
            score += 0.28
        if has_right_context:
            score += 0.32
        if not known_surname and not has_right_context:
            score -= 0.35
        if len(value) == 2 and not (
            has_left_context or has_right_context or context_boost
        ):
            score -= 0.25
        if self._has_adjacent_negative_context(text, start, end, nlp):
            score -= 0.45
        return score

    def _starts_with_known_surname(self, value: str) -> bool:
        return any(
            value.startswith(surname) for surname in COMPOUND_KOREAN_SURNAMES
        ) or (value[0] in COMMON_KOREAN_SURNAMES)

    def _get_nlp(self, context: Dict[str, Any] = None) -> KoreanContextAnalyzer:
        if context:
            analyzer = context.get("korean_nlp")
            if isinstance(analyzer, KoreanContextAnalyzer):
                return analyzer
        if self.nlp is None:
            self.nlp = get_korean_context_analyzer()
        return self.nlp

    def _has_adjacent_negative_context(
        self, text: str, start: int, end: int, nlp: KoreanContextAnalyzer
    ) -> bool:
        left, right = nlp.surrounding_text(text, start, end, chars=12)
        compact_left = re.sub(r"\s+", "", left)
        compact_right = re.sub(r"\s+", "", right)
        return any(
            compact_left.endswith(keyword) or compact_right.startswith(keyword)
            for keyword in NAME_NEGATIVE_CONTEXT
        )

    def _has_overlap(
        self, entities: List[Dict[str, Any]], start: int, end: int
    ) -> bool:
        return any(
            max(start, entity["start"]) < min(end, entity["end"]) for entity in entities
        )

    def _language(self, context: Dict[str, Any] = None) -> str:
        return context.get("language", "ko") if context else "ko"
