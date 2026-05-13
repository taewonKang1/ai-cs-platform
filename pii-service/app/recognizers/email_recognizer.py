# Detects email addresses using regex and basic validation.
import re
from typing import Any, Dict, List

from app.recognizers.base import BaseRecognizer


class EmailRecognizer(BaseRecognizer):
    """Email address recognizer"""

    entity_type = "EMAIL"

    def __init__(self):
        # RFC 5322 compliant email pattern (simplified)
        self.pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        self.compiled_pattern = re.compile(self.pattern)

    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        entities = []

        matches = self.compiled_pattern.finditer(text)
        for match in matches:
            value = match.group()
            if self._is_valid_email(value):
                entities.append(
                    {
                        "type": self.entity_type,
                        "value": value,
                        "start": match.start(),
                        "end": match.end(),
                        "confidence": 0.98,
                        "detector": "regex",
                    }
                )

        return entities

    def _is_valid_email(self, email: str) -> bool:
        """Basic email validation"""
        # Check for common invalid patterns
        if ".." in email or email.startswith(".") or email.endswith("."):
            return False

        # Check domain has at least one dot
        if "@" not in email or "." not in email.split("@")[1]:
            return False

        return True
