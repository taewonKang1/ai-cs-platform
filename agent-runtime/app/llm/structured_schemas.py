"""JSON schemas used with OpenAI Structured Outputs."""

TRIAGE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "intent": {"type": "string"},
        "sub_intent": {"type": ["string", "null"]},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "emotion": {
            "type": ["object", "null"],
            "additionalProperties": True,
            "properties": {
                "level": {"type": "string"},
                "anger_score": {"type": "number"},
                "urgency_score": {"type": "number"},
            },
        },
        "risk": {
            "type": ["object", "null"],
            "additionalProperties": True,
            "properties": {
                "level": {"type": "string"},
                "types": {"type": "array", "items": {"type": "string"}},
            },
        },
        "priority": {"type": "string"},
        "decision": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "answer_allowed": {"type": "boolean"},
                "handoff_required": {"type": "boolean"},
                "compensation_check_required": {"type": "boolean"},
                "rag_required": {"type": "boolean"},
                "grounding_check_required": {"type": "boolean"},
            },
            "required": [
                "answer_allowed",
                "handoff_required",
                "compensation_check_required",
                "rag_required",
                "grounding_check_required",
            ],
        },
        "agent_route": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "intent",
        "sub_intent",
        "confidence",
        "emotion",
        "risk",
        "priority",
        "decision",
        "agent_route",
    ],
}

EVIDENCE_VALIDATION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "grounding_score": {"type": "number", "minimum": 0, "maximum": 1},
        "answer_allowed": {"type": "boolean"},
        "handoff_required": {"type": "boolean"},
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": True,
                "properties": {
                    "code": {"type": "string"},
                    "severity": {"type": "string"},
                    "phrase": {"type": "string"},
                },
                "required": ["code", "severity"],
            },
        },
    },
    "required": ["grounding_score", "answer_allowed", "handoff_required", "issues"],
}

COMPENSATION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "compensation_recommended": {"type": "boolean"},
        "recommended_type": {"type": ["string", "null"]},
        "recommended_amount": {"type": "integer", "minimum": 0},
        "approval_required": {"type": "boolean"},
        "reason": {"type": "string"},
    },
    "required": [
        "compensation_recommended",
        "recommended_type",
        "recommended_amount",
        "approval_required",
        "reason",
    ],
}
