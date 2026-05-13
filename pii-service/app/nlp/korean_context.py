# Provides Korean tokenization and context keyword helpers for recognizers.
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable, List, Optional, Set

FALLBACK_TOKEN_PATTERN = re.compile(r"[가-힣]+|[A-Za-z0-9]+|[^\s]")
WHITESPACE_PATTERN = re.compile(r"\s+")


@dataclass(frozen=True)
class KoreanToken:
    form: str
    tag: str
    start: int
    end: int


class KoreanContextAnalyzer:
    """Small Korean NLP helper used by recognizers.

    Kiwi provides Korean tokenization and POS tags when installed. The regex
    fallback keeps the service available if the optional native wheel cannot
    be imported in a constrained runtime.
    """

    def __init__(self):
        self._kiwi = None
        try:
            from kiwipiepy import Kiwi  # type: ignore[import-untyped]

            self._kiwi = Kiwi()
        except Exception:
            self._kiwi = None

    @property
    def engine_name(self) -> str:
        return "kiwipiepy" if self._kiwi else "regex_fallback"

    @lru_cache(maxsize=512)
    def tokenize(self, text: str) -> List[KoreanToken]:
        if not text:
            return []

        if self._kiwi:
            tokens = []
            for token in self._kiwi.tokenize(text):
                start = int(getattr(token, "start", 0))
                length = int(getattr(token, "len", len(token.form)))
                tokens.append(
                    KoreanToken(
                        form=token.form,
                        tag=token.tag,
                        start=start,
                        end=start + length,
                    )
                )
            return tokens

        return [
            KoreanToken(
                form=match.group(),
                tag="UNK",
                start=match.start(),
                end=match.end(),
            )
            for match in FALLBACK_TOKEN_PATTERN.finditer(text)
        ]

    def surrounding_text(
        self, text: str, start: int, end: int, chars: int = 16
    ) -> tuple[str, str]:
        left = text[max(0, start - chars) : start]
        right = text[end : min(len(text), end + chars)]
        return left, right

    def has_keyword(
        self,
        text: str,
        start: int,
        end: int,
        keywords: Iterable[str],
        chars: int = 16,
    ) -> bool:
        normalized_keywords = {self._compact(keyword) for keyword in keywords}
        left, right = self.surrounding_text(text, start, end, chars)
        surrounding = self._compact(f"{left} {right}")
        return any(keyword in surrounding for keyword in normalized_keywords)

    def has_left_keyword(
        self,
        text: str,
        start: int,
        keywords: Iterable[str],
        chars: int = 16,
    ) -> bool:
        normalized_keywords = {self._compact(keyword) for keyword in keywords}
        left = self._compact(text[max(0, start - chars) : start])
        return any(keyword in left for keyword in normalized_keywords)

    def has_right_keyword(
        self,
        text: str,
        end: int,
        keywords: Iterable[str],
        chars: int = 12,
    ) -> bool:
        normalized_keywords = {self._compact(keyword) for keyword in keywords}
        right = self._compact(text[end : min(len(text), end + chars)])
        return any(right.startswith(keyword) for keyword in normalized_keywords)

    def is_noun_like(self, text: str, allowed_tags: Optional[Set[str]] = None) -> bool:
        tags = allowed_tags or {"NNP", "NNG", "SL"}
        tokens = [token for token in self.tokenize(text) if token.form.strip()]
        if not tokens:
            return False

        lexical_tokens = [
            token for token in tokens if not token.tag.startswith(("J", "E", "S"))
        ]
        if not lexical_tokens:
            return False

        return all(token.tag in tags or token.tag == "UNK" for token in lexical_tokens)

    def _compact(self, value: str) -> str:
        return WHITESPACE_PATTERN.sub("", value)


def get_korean_context_analyzer() -> KoreanContextAnalyzer:
    return KoreanContextAnalyzer()
