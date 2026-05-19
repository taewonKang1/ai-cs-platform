"""Goldset evaluation utilities for RAG and handoff quality."""
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List


@dataclass
class GoldQuestion:
    """A single goldset row."""

    id: str
    tenant_id: str
    question: str
    intent: str
    expected_doc_ids: List[str]
    expected_handoff: bool = False
    expected_answer_contains: List[str] = None


class GoldsetLoader:
    """Load JSONL goldset rows."""

    def load(self, path: str) -> List[GoldQuestion]:
        rows = []
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            payload = json.loads(line)
            rows.append(GoldQuestion(
                id=payload["id"],
                tenant_id=payload.get("tenant_id", "mall_001"),
                question=payload["question"],
                intent=payload.get("intent", "GENERAL_INQUIRY"),
                expected_doc_ids=payload.get("expected_doc_ids", []),
                expected_handoff=payload.get("expected_handoff", False),
                expected_answer_contains=payload.get("expected_answer_contains", []),
            ))
        return rows


class GoldsetEvaluator:
    """Compute retrieval precision, groundedness, and handoff precision."""

    async def evaluate(self, agent, questions: Iterable[GoldQuestion]) -> Dict:
        rows = []
        for question in questions:
            result = await agent.execute(
                trace_id=f"eval_{question.id}",
                tenant_id=question.tenant_id,
                conversation_id=f"eval_conv_{question.id}",
                masked_message=question.question,
                intent=question.intent,
                feature_flags={"rag_answer": True},
            )
            rows.append(self._score_row(question, result))

        return {
            "total": len(rows),
            "retrieval_precision": self._mean(row["retrieval_hit"] for row in rows),
            "groundedness": self._mean(row["grounded"] for row in rows),
            "handoff_precision": self._mean(row["handoff_match"] for row in rows),
            "rows": rows,
        }

    def _score_row(self, question: GoldQuestion, result: Dict) -> Dict:
        source_doc_ids = [
            source.get("metadata", {}).get("doc_id")
            for source in result.get("sources", [])
        ]
        retrieval_hit = bool(set(question.expected_doc_ids) & set(source_doc_ids))
        answer = result.get("answer", "")
        grounded = all(
            token in answer
            for token in (question.expected_answer_contains or [])
        )
        handoff_actual = result.get("confidence", 0.0) == 0.0 or (
            result.get("retrieval_grade", {}).get("corrective_action") == "handoff"
        )
        return {
            "id": question.id,
            "retrieval_hit": retrieval_hit,
            "grounded": grounded or not question.expected_answer_contains,
            "handoff_match": handoff_actual == question.expected_handoff,
            "source_doc_ids": source_doc_ids,
        }

    def _mean(self, values) -> float:
        values = list(values)
        if not values:
            return 0.0
        return sum(1 for value in values if value) / len(values)
