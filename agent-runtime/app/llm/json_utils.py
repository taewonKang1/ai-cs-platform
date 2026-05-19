"""JSON parsing helpers for LLM responses."""
import json
import re
from typing import Any, Dict


FENCED_JSON_PATTERN = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL)


def parse_json_object(text: str) -> Dict[str, Any]:
    """Parse a JSON object from raw or fenced LLM output."""
    stripped = (text or "").strip()
    if not stripped:
        raise ValueError("empty JSON response")

    fenced_match = FENCED_JSON_PATTERN.search(stripped)
    if fenced_match:
        return json.loads(fenced_match.group(1))

    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        start = stripped.find("{")
        end = stripped.rfind("}")
        if start == -1 or end == -1 or start >= end:
            raise
        return json.loads(stripped[start:end + 1])
