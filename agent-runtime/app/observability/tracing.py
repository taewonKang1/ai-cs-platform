"""Trace recording for agent-runtime workflows."""
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import settings


class TraceRecorder:
    """Append trace events to JSONL for local and production collectors."""

    def __init__(self, path: Optional[str] = None):
        self.path = Path(path or settings.trace_log_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record_event(
        self,
        trace_id: str,
        event_type: str,
        payload: Dict[str, Any],
    ) -> None:
        event = {
            "ts": time.time(),
            "trace_id": trace_id,
            "event_type": event_type,
            "payload": payload,
        }
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=False) + "\n")

    def record_summary(
        self,
        trace_id: str,
        tenant_id: str,
        route: List[str],
        latency_ms: int,
        evidence_score: float,
        handoff_required: bool,
        handoff_reason: Optional[str],
        model_tier: str,
        token_usage: Dict[str, Any],
    ) -> None:
        self.record_event(
            trace_id=trace_id,
            event_type="agent.summary",
            payload={
                "tenant_id": tenant_id,
                "route": route,
                "latency_ms": latency_ms,
                "evidence_score": evidence_score,
                "handoff_required": handoff_required,
                "handoff_reason": handoff_reason,
                "model_tier": model_tier,
                "token_usage": token_usage,
            },
        )
