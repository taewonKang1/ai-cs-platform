"""Hybrid retrieval primitives: lexical BM25 plus reciprocal rank fusion."""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from typing import Dict, Iterable, List

from app.rag.models import RetrievedDocument


TOKEN_PATTERN = re.compile(r"[0-9A-Za-z_\-]+|[가-힣]+")


def tokenize(text: str) -> List[str]:
    """Tokenize English, numbers, masked IDs, and Korean words."""
    return [token.lower() for token in TOKEN_PATTERN.findall(text or "")]


class BM25LexicalSearch:
    """Small in-memory BM25 implementation for MVP/local retrieval."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b

    def search(
        self,
        query: str,
        documents: Iterable[Dict],
        limit: int,
    ) -> List[RetrievedDocument]:
        docs = [self._normalize(document) for document in documents]
        if not docs:
            return []

        tokenized_docs = [tokenize(document.content) for document in docs]
        doc_freq = self._document_frequency(tokenized_docs)
        avg_doc_len = sum(len(tokens) for tokens in tokenized_docs) / max(len(docs), 1)
        query_terms = tokenize(query)
        scored = []

        for document, tokens in zip(docs, tokenized_docs):
            score = self._score(query_terms, tokens, doc_freq, len(docs), avg_doc_len)
            if score <= 0:
                continue
            document.score = score
            scored.append(document)

        scored.sort(key=lambda item: item.score, reverse=True)
        for rank, document in enumerate(scored, start=1):
            document.lexical_rank = rank
        return scored[:limit]

    def _normalize(self, document: Dict) -> RetrievedDocument:
        return RetrievedDocument(
            content=document.get("content", ""),
            metadata=document.get("metadata", {}),
            score=float(document.get("score", 0.0)),
        )

    def _document_frequency(self, tokenized_docs: List[List[str]]) -> Counter:
        counter = Counter()
        for tokens in tokenized_docs:
            counter.update(set(tokens))
        return counter

    def _score(
        self,
        query_terms: List[str],
        doc_terms: List[str],
        doc_freq: Counter,
        corpus_size: int,
        avg_doc_len: float,
    ) -> float:
        term_frequency = Counter(doc_terms)
        doc_len = len(doc_terms)
        if doc_len == 0:
            return 0.0

        score = 0.0
        for term in query_terms:
            tf = term_frequency.get(term, 0)
            if tf == 0:
                continue
            df = doc_freq.get(term, 0)
            idf = math.log(1 + (corpus_size - df + 0.5) / (df + 0.5))
            denominator = tf + self.k1 * (1 - self.b + self.b * doc_len / avg_doc_len)
            score += idf * (tf * (self.k1 + 1)) / denominator
        return score


class ReciprocalRankFusion:
    """Fuse multiple ranked lists using RRF."""

    def __init__(self, k: int = 60):
        self.k = k

    def fuse(self, ranked_lists: List[List[RetrievedDocument]], limit: int) -> List[RetrievedDocument]:
        buckets: Dict[str, RetrievedDocument] = {}
        fused_scores = defaultdict(float)

        for ranked_documents in ranked_lists:
            for rank, document in enumerate(ranked_documents, start=1):
                key = document.key
                if key not in buckets:
                    buckets[key] = document
                else:
                    buckets[key] = self._merge(buckets[key], document)
                fused_scores[key] += 1.0 / (self.k + rank)

        fused = list(buckets.values())
        for document in fused:
            document.rrf_score = fused_scores[document.key]

        fused.sort(key=lambda item: item.rrf_score, reverse=True)
        max_score = fused[0].rrf_score if fused else 0.0
        for rank, document in enumerate(fused, start=1):
            if max_score > 0:
                document.score = document.rrf_score / max_score
            else:
                document.score = max(0.0, 1.0 - ((rank - 1) / max(limit, 1)))
        return fused[:limit]

    def _merge(
        self,
        current: RetrievedDocument,
        incoming: RetrievedDocument,
    ) -> RetrievedDocument:
        current.score = max(current.score, incoming.score)
        current.rrf_score = max(current.rrf_score, incoming.rrf_score)
        current.distance = current.distance if current.distance is not None else incoming.distance
        current.vector_rank = current.vector_rank or incoming.vector_rank
        current.lexical_rank = current.lexical_rank or incoming.lexical_rank
        current.metadata = {**incoming.metadata, **current.metadata}
        return current


class HybridSearchEngine:
    """Combine vector and lexical rankings."""

    def __init__(self, lexical_search: BM25LexicalSearch | None = None):
        self.lexical_search = lexical_search or BM25LexicalSearch()
        self.fusion = ReciprocalRankFusion()

    def search(
        self,
        query: str,
        vector_results: List[Dict],
        lexical_documents: Iterable[Dict],
        limit: int,
    ) -> List[RetrievedDocument]:
        vector_ranked = self._normalize_vector_results(vector_results)
        lexical_ranked = self.lexical_search.search(query, lexical_documents, limit * 3)
        return self.fusion.fuse([vector_ranked, lexical_ranked], limit)

    def _normalize_vector_results(self, vector_results: List[Dict]) -> List[RetrievedDocument]:
        normalized = []
        for rank, document in enumerate(vector_results, start=1):
            normalized.append(RetrievedDocument(
                content=document.get("content", ""),
                metadata=document.get("metadata", {}),
                score=float(document.get("score", 0.0)),
                distance=document.get("distance"),
                vector_rank=rank,
            ))
        return normalized
