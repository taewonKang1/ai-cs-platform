# Provides shared NLP context, entity creation, and overlap helpers for recognizers.
from typing import Any, Dict, Iterable, List, Optional

from app.nlp.korean_context import KoreanContextAnalyzer, get_korean_context_analyzer


class ContextRecognizerMixin:
    entity_type: str
    nlp = None

    def _get_nlp(
        self, context: Optional[Dict[str, Any]] = None
    ) -> KoreanContextAnalyzer:
        if context:
            analyzer = context.get("korean_nlp")
            if isinstance(analyzer, KoreanContextAnalyzer):
                return analyzer
        if self.nlp is None:
            self.nlp = get_korean_context_analyzer()
        return self.nlp

    def _has_context(
        self,
        text: str,
        start: int,
        end: int,
        keywords: Iterable[str],
        context: Optional[Dict[str, Any]] = None,
        chars: int = 18,
    ) -> bool:
        return self._get_nlp(context).has_keyword(text, start, end, keywords, chars)

    def _add_entity(
        self,
        entities: List[Dict[str, Any]],
        value: str,
        start: int,
        end: int,
        confidence: float,
        detector: str,
        reason: str,
    ) -> None:
        entities.append(
            {
                "type": self.entity_type,
                "value": value,
                "start": start,
                "end": end,
                "confidence": min(confidence, 0.99),
                "detector": detector,
                "debug_reason": reason,
            }
        )

    def _has_overlap(
        self,
        entities: List[Dict[str, Any]],
        start: int,
        end: int,
    ) -> bool:
        return any(
            max(start, entity["start"]) < min(end, entity["end"]) for entity in entities
        )
