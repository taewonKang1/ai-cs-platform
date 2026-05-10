import re
import uuid
from typing import List, Dict, Any, Optional
from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider
import spacy

from app.schemas.pii import (
    MaskRequest,
    MaskResponse,
    DetectRequest,
    DetectResponse,
    TestPatternRequest,
    TestPatternResponse,
    PIIEntity,
)
from app.recognizers.base import BaseRecognizer
from app.recognizers.phone_recognizer import PhoneRecognizer
from app.recognizers.email_recognizer import EmailRecognizer
from app.recognizers.rrn_recognizer import RRNRecognizer
from app.recognizers.card_recognizer import CardRecognizer
from app.recognizers.address_recognizer import AddressRecognizer
from app.recognizers.name_recognizer import NameRecognizer
from app.core.config import settings


class PIIService:
    def __init__(self):
        # Initialize NLP engine with Korean support (optional)
        nlp_engine = None
        try:
            import spacy
            spacy.load("ko_core_news_sm")
            nlp_configuration = {
                "nlp_engine_name": "spacy",
                "models": [{"lang_code": "ko", "model_name": "ko_core_news_sm"}],
            }
            provider = NlpEngineProvider(nlp_configuration=nlp_configuration)
            nlp_engine = provider.create_engine()
        except (OSError, ImportError):
            # NLP not available, continue without it
            pass

        # Initialize Presidio engines
        self.analyzer = AnalyzerEngine(nlp_engine=nlp_engine) if nlp_engine else AnalyzerEngine()
        self.anonymizer = AnonymizerEngine()

        # Custom recognizers
        self.recognizers: List[BaseRecognizer] = [
            PhoneRecognizer(),
            EmailRecognizer(),
            RRNRecognizer(),
            CardRecognizer(),
            AddressRecognizer(),
            NameRecognizer(),
        ]

        # Entity counter for unique masks
        self.entity_counters: Dict[str, int] = {}

    async def mask_text(self, request: MaskRequest) -> MaskResponse:
        """Mask personal information in text"""
        # Validate input
        if len(request.text) > settings.max_text_length:
            raise ValueError(f"Text too long: max {settings.max_text_length} characters")

        # Detect entities
        entities = await self._detect_entities(request)

        # Generate masked text
        masked_text = request.text
        masked_entities = []

        for entity in entities:
            mask_token = self._generate_mask_token(entity["type"])
            masked_text = masked_text.replace(entity["value"], mask_token, 1)
            masked_entities.append(
                PIIEntity(
                    type=entity["type"],
                    value=entity["value"],  # Only for internal use
                    mask=mask_token,
                    start=entity["start"],
                    end=entity["end"],
                    confidence=entity["confidence"],
                    detector=entity["detector"],
                )
            )

        # Calculate risk level
        risk_level = self._calculate_risk_level(entities)

        return MaskResponse(
            trace_id=request.trace_id,
            masked_text=masked_text,
            has_pii=len(entities) > 0,
            risk_level=risk_level,
            entities=masked_entities,
        )

    async def detect_text(self, request: DetectRequest) -> DetectResponse:
        """Detect personal information without masking"""
        # Validate input
        if len(request.text) > settings.max_text_length:
            raise ValueError(f"Text too long: max {settings.max_text_length} characters")

        # Detect entities
        entities = await self._detect_entities(request)

        # Calculate risk level
        risk_level = self._calculate_risk_level(entities)

        return DetectResponse(
            trace_id=request.trace_id,
            has_pii=len(entities) > 0,
            risk_level=risk_level,
            entities=[
                PIIEntity(
                    type=entity.type,
                    value=None,  # Don't expose original value
                    mask=self._generate_mask_token(entity.type),
                    start=entity.start,
                    end=entity.end,
                    confidence=entity.confidence,
                    detector=entity.detector,
                )
                for entity in entities
            ],
        )

    async def test_pattern(self, request: TestPatternRequest) -> TestPatternResponse:
        """Test custom regex pattern"""
        try:
            pattern = re.compile(request.pattern)
            matches = pattern.findall(request.test_text)
            return TestPatternResponse(matches=matches, valid=True)
        except re.error as e:
            return TestPatternResponse(matches=[], valid=False)

    async def _detect_entities(self, request) -> List[Dict[str, Any]]:
        """Detect PII entities using custom recognizers and NLP"""
        entities = []

        # Use custom recognizers
        for recognizer in self.recognizers:
            recognizer_entities = recognizer.recognize(
                request.text,
                context={"language": request.language, "tenant_id": request.tenant_id}
            )
            entities.extend(recognizer_entities)

        # Use Presidio NLP analyzer for additional entities (disabled for now)
        # if hasattr(self.analyzer, 'nlp_engine') and self.analyzer.nlp_engine and request.language == "ko":
        #     presidio_results = self.analyzer.analyze(
        #         text=request.text,
        #         language="ko",
        #         entities=["PERSON", "LOCATION"]  # Only use for PERSON and LOCATION, avoid conflicts
        #     )
        #     for result in presidio_results:
        #         # Only add if confidence is high enough and not overlapping with custom
        #         if result.score > 0.7:
        #             entity = {
        #                 "type": result.entity_type,
        #                 "value": request.text[result.start:result.end],
        #                 "start": result.start,
        #                 "end": result.end,
        #                 "confidence": result.score,
        #                 "detector": "PresidioNLP"
        #             }
        #             entities.append(entity)

        # Custom patterns
        if hasattr(request, 'custom_patterns') and request.custom_patterns:
            for pattern_config in request.custom_patterns:
                custom_entities = self._detect_custom_pattern(
                    request.text, pattern_config
                )
                entities.extend(custom_entities)

        # Merge overlapping entities
        entities = self._merge_entities(entities)

        # Filter low confidence entities
        entities = [e for e in entities if e["confidence"] > 0.5]

        return entities

    def _detect_custom_pattern(self, text: str, pattern_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Detect using custom regex pattern"""
        pattern = pattern_config.get("pattern", "")
        entity_type = pattern_config.get("entity_type", "CUSTOM")

        try:
            regex = re.compile(pattern)
            matches = list(regex.finditer(text))

            entities = []
            for match in matches:
                entities.append({
                    "type": entity_type,
                    "value": match.group(),
                    "start": match.start(),
                    "end": match.end(),
                    "confidence": 0.95,
                    "detector": "custom_regex",
                })

            return entities
        except re.error:
            return []

    def _merge_entities(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Merge overlapping entities, preferring longer ones"""
        if not entities:
            return entities

        # Sort by start position, then by length (longer first)
        entities.sort(key=lambda x: (x["start"], -(x["end"] - x["start"])))

        merged = []
        for entity in entities:
            # Check for overlap with last merged entity
            if merged and entity["start"] < merged[-1]["end"]:
                # Overlap: keep the longer one
                if (entity["end"] - entity["start"]) > (merged[-1]["end"] - merged[-1]["start"]):
                    merged[-1] = entity
            else:
                merged.append(entity)

        return merged

    def _generate_mask_token(self, entity_type: str) -> str:
        """Generate unique mask token"""
        if entity_type not in self.entity_counters:
            self.entity_counters[entity_type] = 0

        self.entity_counters[entity_type] += 1
        return f"[{entity_type}_{self.entity_counters[entity_type]}]"

    def _calculate_risk_level(self, entities: List[Dict[str, Any]]) -> str:
        """Calculate risk level based on detected entities"""
        high_risk_types = {"RRN", "CARD", "ACCOUNT"}
        medium_risk_types = {"ADDRESS", "BANK", "COURIER"}

        has_high = any(e["type"] in high_risk_types for e in entities)
        has_medium = any(e["type"] in medium_risk_types for e in entities)

        if has_high:
            return "high"
        elif has_medium:
            return "medium"
        elif entities:
            return "low"
        else:
            return "none"