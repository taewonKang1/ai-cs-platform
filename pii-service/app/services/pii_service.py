# Orchestrates PII detection, masking, debug tracing, custom patterns, and fail-closed checks.
import re
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.nlp.korean_context import get_korean_context_analyzer
from app.recognizers.base import BaseRecognizer
from app.recognizers.registry import default_recognizers, high_recall_recognizers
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
    MAX_CUSTOM_PATTERN_MATCHES = 100
    DEFAULT_CUSTOM_PATTERN_MIN_LENGTH = 2

    def __init__(self):
        self.korean_nlp = get_korean_context_analyzer()
        self.recognizers: List[BaseRecognizer] = default_recognizers()
        self.high_recall_recognizers: List[BaseRecognizer] = high_recall_recognizers()

    async def mask_text(self, request: MaskRequest) -> MaskResponse:
        """Mask personal information in text"""
        self._validate_text(request.text)

        entities = await self._detect_entities(request)

        mask_counters: Dict[str, int] = {}
        masked_text, masked_entities = self._mask_text_with_entities(
            request.text, entities, mask_counters
        )

        residual_entities = self._detect_residual_entities(masked_text, request)
        failed_closed = bool(residual_entities)
        residual_pii_entities: List[PIIEntity] = []
        if residual_entities:
            masked_text, residual_pii_entities = self._mask_text_with_entities(
                masked_text, residual_entities, mask_counters
            )

        risk_level = "high" if failed_closed else self._calculate_risk_level(entities)

        return MaskResponse(
            trace_id=request.trace_id,
            masked_text=masked_text,
            has_pii=len(entities) > 0 or failed_closed,
            risk_level=risk_level,
            entities=masked_entities,
            failed_closed=failed_closed,
            residual_entities=residual_pii_entities,
        )

    async def detect_text(self, request: DetectRequest) -> DetectResponse:
        """Detect personal information without masking"""
        self._validate_text(request.text)
        entities = await self._detect_entities(request)
        risk_level = self._calculate_risk_level(entities)

        mask_counters: Dict[str, int] = {}
        return DetectResponse(
            trace_id=request.trace_id,
            has_pii=len(entities) > 0,
            risk_level=risk_level,
            entities=[
                self._to_pii_entity(
                    entity,
                    mask=self._generate_mask_token(entity["type"], mask_counters),
                    value=None,
                )
                for entity in entities
            ],
        )

    async def debug_nlp(self, request: NLPDebugRequest) -> NLPDebugResponse:
        """Return step-by-step NLP and recognizer results for Swagger debugging."""
        self._validate_text(request.text)

        pipeline = self._build_detection_pipeline(request)
        masked_preview = self._mask_text_preview(
            request.text, pipeline["final_entities"]
        )

        return NLPDebugResponse(
            trace_id=request.trace_id,
            language=request.language,
            nlp_engine=self.korean_nlp.engine_name,
            tokens=self._debug_tokens(request),
            recognizers=self._recognizer_debug_results(pipeline["recognizers"]),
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
        regex, error = self._compile_custom_pattern(request)
        if error or regex is None:
            return TestPatternResponse(matches=[], valid=False, error=error)

        min_length = self._custom_pattern_min_length(request)
        matches = [
            match.group()
            for match in regex.finditer(request.test_text)
            if match.end() > match.start() and len(match.group()) >= min_length
        ]
        return TestPatternResponse(
            matches=matches[: self.MAX_CUSTOM_PATTERN_MATCHES],
            valid=True,
            error=None,
        )

    async def _detect_entities(self, request) -> List[Dict[str, Any]]:
        """Detect PII entities using custom recognizers and NLP"""
        return self._build_detection_pipeline(request)["final_entities"]

    def _build_detection_pipeline(self, request) -> Dict[str, Any]:
        """Run recognizers and keep intermediate results for debug responses."""
        entities = []
        recognizer_results = []
        options = getattr(request, "options", None) or {}
        paranoid = self._is_paranoid(options)
        threshold = self._confidence_threshold(options)
        recognizer_context = {
            "language": request.language,
            "tenant_id": request.tenant_id,
            "korean_nlp": self.korean_nlp,
            "paranoid": paranoid,
        }

        # Use custom recognizers
        recognizers = list(self.recognizers)
        if paranoid:
            recognizers.extend(self.high_recall_recognizers)

        for recognizer in recognizers:
            enabled = self._is_entity_enabled(recognizer.entity_type, options)
            skipped_reason = None
            recognizer_entities = []
            if not enabled:
                skipped_reason = "disabled_by_options"
            else:
                recognizer_entities = [
                    self._prepare_entity(entity, recognizer.stage, "raw_candidate")
                    for entity in recognizer.recognize(
                        request.text,
                        context=recognizer_context,
                    )
                ]
                entities.extend(recognizer_entities)
            recognizer_results.append(
                {
                    "recognizer": recognizer.__class__.__name__,
                    "entity_type": recognizer.entity_type,
                    "stage": recognizer.stage,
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
                custom_entities: List[Dict[str, Any]] = []
                regex, pattern_error = self._compile_custom_pattern(pattern_config)
                if not enabled:
                    skipped_reason = "disabled_by_options"
                elif pattern_error:
                    skipped_reason = pattern_error
                    custom_entities = []
                else:
                    custom_entities = [
                        self._prepare_entity(
                            entity,
                            "stage1_strong_pattern",
                            "raw_candidate",
                        )
                        for entity in self._detect_custom_pattern(
                            request.text,
                            pattern_config,
                            regex,
                        )
                    ]
                    entities.extend(custom_entities)
                recognizer_results.append(
                    {
                        "recognizer": f"CustomPatternRecognizer#{index}",
                        "entity_type": entity_type,
                        "stage": "stage1_strong_pattern",
                        "enabled": enabled,
                        "skipped_reason": skipped_reason,
                        "entities": custom_entities,
                    }
                )

        raw_entities = list(entities)
        filtered_entities = [
            self._prepare_entity(
                entity, entity.get("stage"), "passed_confidence_filter"
            )
            for entity in raw_entities
            if entity["confidence"] > threshold
        ]
        filtered_out_entities = [
            self._prepare_entity(
                entity,
                entity.get("stage"),
                f"confidence {entity['confidence']:.2f} <= threshold {threshold:.2f}",
            )
            for entity in raw_entities
            if entity["confidence"] <= threshold
        ]
        final_entities = [
            self._prepare_entity(entity, entity.get("stage"), "accepted_for_masking")
            for entity in self._merge_entities(filtered_entities)
        ]
        final_entity_keys = {self._entity_key(entity) for entity in final_entities}
        merged_out_entities = [
            self._prepare_entity(
                entity,
                entity.get("stage"),
                "overlapped_with_higher_rank_entity",
            )
            for entity in filtered_entities
            if self._entity_key(entity) not in final_entity_keys
        ]

        return {
            "recognizers": recognizer_results,
            "raw_entities": raw_entities,
            "filtered_out_entities": filtered_out_entities,
            "merged_out_entities": merged_out_entities,
            "final_entities": final_entities,
        }

    def _validate_text(self, text: str) -> None:
        if len(text) > settings.max_text_length:
            raise ValueError(
                f"Text too long: max {settings.max_text_length} characters"
            )

    def _debug_tokens(self, request: NLPDebugRequest) -> List[NLPToken]:
        if not request.include_tokens or request.language != "ko":
            return []
        return [
            NLPToken(
                form=token.form,
                tag=token.tag,
                start=token.start,
                end=token.end,
            )
            for token in self.korean_nlp.tokenize(request.text)
        ]

    def _recognizer_debug_results(
        self, recognizer_results: List[Dict[str, Any]]
    ) -> List[RecognizerDebugResult]:
        return [
            RecognizerDebugResult(
                recognizer=result["recognizer"],
                entity_type=result["entity_type"],
                stage=result["stage"],
                enabled=result["enabled"],
                skipped_reason=result["skipped_reason"],
                entities=[
                    self._to_debug_entity(entity) for entity in result["entities"]
                ],
            )
            for result in recognizer_results
        ]

    def _prepare_entity(
        self,
        entity: Dict[str, Any],
        stage: Optional[str] = None,
        reason: Optional[str] = None,
    ) -> Dict[str, Any]:
        prepared = dict(entity)
        if stage:
            prepared["stage"] = stage
        prepared["debug_reason"] = reason or prepared.get("debug_reason")
        return prepared

    def _entity_key(self, entity: Dict[str, Any]) -> tuple:
        return (
            entity["type"],
            entity["value"],
            entity["start"],
            entity["end"],
            entity["detector"],
        )

    def _mask_text_preview(self, text: str, entities: List[Dict[str, Any]]) -> str:
        return self._mask_text_with_entities(text, entities, {})[0]

    def _mask_text_with_entities(
        self, text: str, entities: List[Dict[str, Any]], counters: Dict[str, int]
    ) -> tuple[str, List[PIIEntity]]:
        masked_text_parts = []
        last_index = 0
        masked_entities = []

        for entity in sorted(entities, key=lambda x: x["start"]):
            if not self._is_valid_entity_span(text, entity, last_index):
                continue
            mask_token = self._generate_mask_token(entity["type"], counters)
            masked_text_parts.append(text[last_index : entity["start"]])
            masked_text_parts.append(mask_token)
            last_index = entity["end"]
            masked_entities.append(
                self._to_pii_entity(entity, mask=mask_token, value=entity["value"])
            )

        masked_text_parts.append(text[last_index:])
        return "".join(masked_text_parts), masked_entities

    def _detect_residual_entities(
        self, masked_text: str, original_request: MaskRequest
    ) -> List[Dict[str, Any]]:
        residual_options = dict(original_request.options or {})
        residual_options["mode"] = "paranoid"
        residual_request = original_request.model_copy(
            update={
                "text": masked_text,
                "custom_patterns": None,
                "options": residual_options,
            }
        )
        residual_entities = self._build_detection_pipeline(residual_request)[
            "final_entities"
        ]
        return [
            self._prepare_entity(
                entity,
                entity.get("stage"),
                "post_mask_second_pass_detected_residual_pii",
            )
            for entity in residual_entities
            if not self._is_mask_token(entity["value"])
        ]

    def _to_debug_entity(self, entity: Dict[str, Any]) -> DebugEntity:
        return DebugEntity(
            type=entity["type"],
            value=entity["value"],
            start=entity["start"],
            end=entity["end"],
            confidence=entity["confidence"],
            detector=entity["detector"],
            stage=entity.get("stage"),
            reason=entity.get("debug_reason"),
        )

    def _to_pii_entity(
        self, entity: Dict[str, Any], mask: str, value: Optional[str]
    ) -> PIIEntity:
        return PIIEntity(
            type=entity["type"],
            value=value,
            mask=mask,
            start=entity["start"],
            end=entity["end"],
            confidence=entity["confidence"],
            detector=entity["detector"],
            stage=entity.get("stage"),
            reason=entity.get("debug_reason"),
        )

    def _detect_custom_pattern(
        self,
        text: str,
        pattern_config: Dict[str, Any],
        compiled_pattern: Optional[re.Pattern] = None,
    ) -> List[Dict[str, Any]]:
        """Detect using custom regex pattern"""
        regex = compiled_pattern
        if regex is None:
            regex, error = self._compile_custom_pattern(pattern_config)
            if error or regex is None:
                return []

        entity_type = self._pattern_value(pattern_config, "entity_type", "CUSTOM")
        min_length = self._custom_pattern_min_length(pattern_config)

        entities = []
        for match in regex.finditer(text):
            value = match.group()
            if match.end() <= match.start() or len(value) < min_length:
                continue
            entities.append(
                {
                    "type": entity_type,
                    "value": value,
                    "start": match.start(),
                    "end": match.end(),
                    "confidence": 0.95,
                    "detector": "custom_regex",
                }
            )
            if len(entities) >= self.MAX_CUSTOM_PATTERN_MATCHES:
                break

        return entities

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

    def _is_entity_enabled(self, entity_type: str, options: Dict[str, Any]) -> bool:
        option_name = {
            "NAME": "mask_name",
            "PHONE": "mask_phone",
            "EMAIL": "mask_email",
            "ADDRESS": "mask_address",
            "RRN": "mask_rrn",
            "CARD": "mask_card",
            "ACCOUNT": "mask_account",
            "BANK": "mask_bank",
            "BUSINESS_NO": "mask_business_no",
            "PASSPORT": "mask_passport",
            "DRIVER_LICENSE": "mask_driver_license",
            "ORDER_ID": "mask_order_id",
            "TRACKING_NO": "mask_tracking_no",
            "MEMBER_ID": "mask_member_id",
            "KAKAO_ID": "mask_kakao_id",
            "DELIVERY_SECRET": "mask_delivery_secret",
            "SENSITIVE_NUMBER": "mask_sensitive_number",
        }.get(entity_type)

        if option_name and option_name in options:
            return bool(options[option_name])
        return True

    def _is_paranoid(self, options: Dict[str, Any]) -> bool:
        mode = str(options.get("mode", "")).lower()
        return bool(options.get("paranoid")) or mode in {"paranoid", "high_recall"}

    def _confidence_threshold(self, options: Dict[str, Any]) -> float:
        return 0.35 if self._is_paranoid(options) else 0.5

    def _is_mask_token(self, value: str) -> bool:
        return bool(re.fullmatch(r"\[[A-Z_]+_\d+\]", value))

    def _pattern_value(self, pattern_config: Any, key: str, default: Any = None) -> Any:
        if isinstance(pattern_config, dict):
            return pattern_config.get(key, default)
        return getattr(pattern_config, key, default)

    def _compile_custom_pattern(
        self, pattern_config: Any
    ) -> tuple[Optional[re.Pattern], Optional[str]]:
        pattern = self._pattern_value(pattern_config, "pattern", "")
        if not isinstance(pattern, str) or not pattern.strip():
            return None, "custom_pattern_empty"

        try:
            regex = re.compile(pattern)
        except re.error as error:
            return None, f"custom_pattern_invalid: {error}"

        if regex.search("") is not None:
            return None, "custom_pattern_matches_empty_string"
        return regex, None

    def _custom_pattern_min_length(self, pattern_config: Any) -> int:
        value = self._pattern_value(
            pattern_config,
            "min_length",
            self.DEFAULT_CUSTOM_PATTERN_MIN_LENGTH,
        )
        try:
            return max(1, int(value))
        except (TypeError, ValueError):
            return self.DEFAULT_CUSTOM_PATTERN_MIN_LENGTH

    def _is_valid_entity_span(
        self,
        text: str,
        entity: Dict[str, Any],
        last_index: int,
    ) -> bool:
        start = entity.get("start")
        end = entity.get("end")
        return (
            isinstance(start, int)
            and isinstance(end, int)
            and 0 <= start < end <= len(text)
            and start >= last_index
        )

    def _calculate_risk_level(self, entities: List[Dict[str, Any]]) -> str:
        """Calculate risk level based on detected entities"""
        high_risk_types = {
            "RRN",
            "CARD",
            "ACCOUNT",
            "BUSINESS_NO",
            "PASSPORT",
            "DRIVER_LICENSE",
            "DELIVERY_SECRET",
        }
        medium_risk_types = {
            "ADDRESS",
            "BANK",
            "COURIER",
            "TRACKING_NO",
            "ORDER_ID",
            "MEMBER_ID",
            "KAKAO_ID",
            "SENSITIVE_NUMBER",
        }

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
