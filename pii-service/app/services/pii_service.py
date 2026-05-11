import re
from typing import Any, Dict, List

from app.core.config import settings
from app.nlp.korean_context import get_korean_context_analyzer
from app.recognizers.address_recognizer import AddressRecognizer
from app.recognizers.base import BaseRecognizer
from app.recognizers.card_recognizer import CardRecognizer
from app.recognizers.email_recognizer import EmailRecognizer
from app.recognizers.name_recognizer import NameRecognizer
from app.recognizers.phone_recognizer import PhoneRecognizer
from app.recognizers.rrn_recognizer import RRNRecognizer
from app.schemas.pii import (
    DebugEntity,
    DetectRequest,
    DetectResponse,
    MaskRequest,
    MaskResponse,
    NLPDebugRequest,
    NLPDebugResponse,
    NLPToken,
    PIIEntity,
    RecognizerDebugResult,
    TestPatternRequest,
    TestPatternResponse,
)


class PIIService:
    def __init__(self):
        self.korean_nlp = get_korean_context_analyzer()
        self.recognizers: List[BaseRecognizer] = [
            PhoneRecognizer(),
            EmailRecognizer(),
            RRNRecognizer(),
            CardRecognizer(),
            AddressRecognizer(),
            NameRecognizer(),
        ]

    async def mask_text(self, request: MaskRequest) -> MaskResponse:
        """Mask personal information in text"""
        # Validate input
        if len(request.text) > settings.max_text_length:
            raise ValueError(
                f"Text too long: max {settings.max_text_length} characters"
            )

        # Detect entities
        entities = await self._detect_entities(request)

        # Generate masked text from original spans so repeated values do not
        # replace the wrong occurrence.
        masked_text_parts = []
        last_index = 0
        masked_entities = []
        mask_counters: Dict[str, int] = {}

        for entity in sorted(entities, key=lambda x: x["start"]):
            mask_token = self._generate_mask_token(entity["type"], mask_counters)
            masked_text_parts.append(request.text[last_index : entity["start"]])
            masked_text_parts.append(mask_token)
            last_index = entity["end"]
            masked_entities.append(
                PIIEntity(
                    type=entity["type"],
                    value=entity["value"],
                    mask=mask_token,
                    start=entity["start"],
                    end=entity["end"],
                    confidence=entity["confidence"],
                    detector=entity["detector"],
                )
            )

        masked_text_parts.append(request.text[last_index:])
        masked_text = "".join(masked_text_parts)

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
            raise ValueError(
                f"Text too long: max {settings.max_text_length} characters"
            )

        # Detect entities
        entities = await self._detect_entities(request)

        # Calculate risk level
        risk_level = self._calculate_risk_level(entities)

        mask_counters: Dict[str, int] = {}
        return DetectResponse(
            trace_id=request.trace_id,
            has_pii=len(entities) > 0,
            risk_level=risk_level,
            entities=[
                PIIEntity(
                    type=entity["type"],
                    value=None,  # Don't expose original value
                    mask=self._generate_mask_token(entity["type"], mask_counters),
                    start=entity["start"],
                    end=entity["end"],
                    confidence=entity["confidence"],
                    detector=entity["detector"],
                )
                for entity in entities
            ],
        )

    async def debug_nlp(self, request: NLPDebugRequest) -> NLPDebugResponse:
        """Return step-by-step NLP and recognizer results for Swagger debugging."""
        if len(request.text) > settings.max_text_length:
            raise ValueError(
                f"Text too long: max {settings.max_text_length} characters"
            )

        pipeline = self._build_detection_pipeline(request)
        tokens = []
        if request.include_tokens and request.language == "ko":
            tokens = [
                NLPToken(
                    form=token.form,
                    tag=token.tag,
                    start=token.start,
                    end=token.end,
                )
                for token in self.korean_nlp.tokenize(request.text)
            ]

        masked_preview = self._mask_text_preview(
            request.text, pipeline["final_entities"]
        )

        return NLPDebugResponse(
            trace_id=request.trace_id,
            language=request.language,
            nlp_engine=self.korean_nlp.engine_name,
            tokens=tokens,
            recognizers=[
                RecognizerDebugResult(
                    recognizer=result["recognizer"],
                    entity_type=result["entity_type"],
                    enabled=result["enabled"],
                    skipped_reason=result["skipped_reason"],
                    entities=[
                        self._to_debug_entity(entity) for entity in result["entities"]
                    ],
                )
                for result in pipeline["recognizers"]
            ],
            raw_entities=[
                self._to_debug_entity(entity) for entity in pipeline["raw_entities"]
            ],
            filtered_out_entities=[
                self._to_debug_entity(entity)
                for entity in pipeline["filtered_out_entities"]
            ],
            merged_out_entities=[
                self._to_debug_entity(entity)
                for entity in pipeline["merged_out_entities"]
            ],
            final_entities=[
                self._to_debug_entity(entity) for entity in pipeline["final_entities"]
            ],
            masked_preview=masked_preview,
            risk_level=self._calculate_risk_level(pipeline["final_entities"]),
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
        return self._build_detection_pipeline(request)["final_entities"]

    def _build_detection_pipeline(self, request) -> Dict[str, Any]:
        """Run recognizers and keep intermediate results for debug responses."""
        entities = []
        recognizer_results = []
        options = getattr(request, "options", None) or {}
        recognizer_context = {
            "language": request.language,
            "tenant_id": request.tenant_id,
            "korean_nlp": self.korean_nlp,
        }

        # Use custom recognizers
        for recognizer in self.recognizers:
            enabled = self._is_entity_enabled(recognizer.entity_type, options)
            skipped_reason = None
            recognizer_entities = []
            if not enabled:
                skipped_reason = "disabled_by_options"
            else:
                recognizer_entities = recognizer.recognize(
                    request.text,
                    context=recognizer_context,
                )
                entities.extend(recognizer_entities)
            recognizer_results.append(
                {
                    "recognizer": recognizer.__class__.__name__,
                    "entity_type": recognizer.entity_type,
                    "enabled": enabled,
                    "skipped_reason": skipped_reason,
                    "entities": recognizer_entities,
                }
            )

        # Custom patterns
        if hasattr(request, "custom_patterns") and request.custom_patterns:
            for index, pattern_config in enumerate(request.custom_patterns, start=1):
                entity_type = self._pattern_value(
                    pattern_config, "entity_type", "CUSTOM"
                )
                enabled = self._is_entity_enabled(entity_type, options)
                skipped_reason = None
                custom_entities = []
                if not enabled:
                    skipped_reason = "disabled_by_options"
                else:
                    custom_entities = self._detect_custom_pattern(
                        request.text, pattern_config
                    )
                    entities.extend(custom_entities)
                recognizer_results.append(
                    {
                        "recognizer": f"CustomPatternRecognizer#{index}",
                        "entity_type": entity_type,
                        "enabled": enabled,
                        "skipped_reason": skipped_reason,
                        "entities": custom_entities,
                    }
                )

        raw_entities = list(entities)
        filtered_entities = [e for e in raw_entities if e["confidence"] > 0.5]
        filtered_out_entities = [e for e in raw_entities if e["confidence"] <= 0.5]
        final_entities = self._merge_entities(filtered_entities)
        merged_out_entities = [
            entity for entity in filtered_entities if entity not in final_entities
        ]

        return {
            "recognizers": recognizer_results,
            "raw_entities": raw_entities,
            "filtered_out_entities": filtered_out_entities,
            "merged_out_entities": merged_out_entities,
            "final_entities": final_entities,
        }

    def _mask_text_preview(self, text: str, entities: List[Dict[str, Any]]) -> str:
        masked_text_parts = []
        last_index = 0
        mask_counters: Dict[str, int] = {}

        for entity in sorted(entities, key=lambda x: x["start"]):
            mask_token = self._generate_mask_token(entity["type"], mask_counters)
            masked_text_parts.append(text[last_index : entity["start"]])
            masked_text_parts.append(mask_token)
            last_index = entity["end"]

        masked_text_parts.append(text[last_index:])
        return "".join(masked_text_parts)

    def _to_debug_entity(self, entity: Dict[str, Any]) -> DebugEntity:
        return DebugEntity(
            type=entity["type"],
            value=entity["value"],
            start=entity["start"],
            end=entity["end"],
            confidence=entity["confidence"],
            detector=entity["detector"],
        )

    def _detect_custom_pattern(
        self, text: str, pattern_config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Detect using custom regex pattern"""
        pattern = self._pattern_value(pattern_config, "pattern", "")
        entity_type = self._pattern_value(pattern_config, "entity_type", "CUSTOM")

        try:
            regex = re.compile(pattern)
            matches = list(regex.finditer(text))

            entities = []
            for match in matches:
                entities.append(
                    {
                        "type": entity_type,
                        "value": match.group(),
                        "start": match.start(),
                        "end": match.end(),
                        "confidence": 0.95,
                        "detector": "custom_regex",
                    }
                )

            return entities
        except re.error:
            return []

    def _merge_entities(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Merge overlapping entities, preferring longer and more sensitive ones."""
        if not entities:
            return entities

        merged: List[Dict[str, Any]] = []
        for entity in sorted(entities, key=lambda x: (x["start"], x["end"])):
            overlaps = [
                existing
                for existing in merged
                if max(entity["start"], existing["start"])
                < min(entity["end"], existing["end"])
            ]
            if not overlaps:
                merged.append(entity)
                continue

            if all(
                self._entity_rank(entity) > self._entity_rank(existing)
                for existing in overlaps
            ):
                merged = [existing for existing in merged if existing not in overlaps]
                merged.append(entity)
            else:
                continue

        return sorted(merged, key=lambda x: x["start"])

    def _entity_rank(self, entity: Dict[str, Any]) -> tuple:
        length = entity["end"] - entity["start"]
        sensitivity = {
            "RRN": 100,
            "CARD": 90,
            "ACCOUNT": 80,
            "ADDRESS": 70,
            "PHONE": 60,
            "EMAIL": 60,
            "NAME": 50,
        }.get(entity["type"], 40)
        return (length, entity["confidence"], sensitivity)

    def _generate_mask_token(self, entity_type: str, counters: Dict[str, int]) -> str:
        """Generate unique mask token"""
        if entity_type not in counters:
            counters[entity_type] = 0

        counters[entity_type] += 1
        return f"[{entity_type}_{counters[entity_type]}]"

    def _is_entity_enabled(self, entity_type: str, options: Dict[str, bool]) -> bool:
        option_name = {
            "NAME": "mask_name",
            "PHONE": "mask_phone",
            "EMAIL": "mask_email",
            "ADDRESS": "mask_address",
            "RRN": "mask_rrn",
            "CARD": "mask_card",
            "ACCOUNT": "mask_account",
            "ORDER_ID": "mask_order_id",
            "TRACKING_NO": "mask_tracking_no",
            "DELIVERY_SECRET": "mask_delivery_secret",
        }.get(entity_type)

        if option_name and option_name in options:
            return bool(options[option_name])
        return True

    def _pattern_value(self, pattern_config: Any, key: str, default: Any = None) -> Any:
        if isinstance(pattern_config, dict):
            return pattern_config.get(key, default)
        return getattr(pattern_config, key, default)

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
