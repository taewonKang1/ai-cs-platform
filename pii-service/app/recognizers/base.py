# Defines the abstract base interface shared by all PII recognizers.
from abc import ABC, abstractmethod
from typing import Any, Dict, List


class BaseRecognizer(ABC):
    """Base class for PII recognizers"""

    entity_type: str
    stage: str = "stage1_strong_pattern"

    @abstractmethod
    def recognize(self, text: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Recognize PII entities in text

        Args:
            text: Input text
            context: Additional context (language, tenant_id, etc.)

        Returns:
            List of detected entities with keys:
            - type: entity type
            - value: matched text
            - start: start position
            - end: end position
            - confidence: confidence score (0-1)
            - detector: detector name
        """
        pass
