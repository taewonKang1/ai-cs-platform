"""PII fail-closed guard for agent-runtime input."""
import re
from typing import Dict, List


class PIIGuard:
    """Detect obvious unmasked PII that should not reach the LLM."""

    PATTERNS = {
        "phone": re.compile(r"(?<!\d)01[016789]-?\d{3,4}-?\d{4}(?!\d)"),
        "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "resident_id": re.compile(r"\b\d{6}-[1-4]\d{6}\b"),
    }

    def inspect(self, text: str) -> Dict:
        findings: List[Dict] = []
        for pii_type, pattern in self.PATTERNS.items():
            if pattern.search(text or ""):
                findings.append({"type": pii_type, "severity": "blocker"})
        return {
            "has_unmasked_pii": bool(findings),
            "findings": findings,
        }
