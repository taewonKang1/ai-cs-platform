from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    company_id: int
    conversation_id: int | None
    question: str
    top_k: int

    intent_name: str
    intent_confidence: float
    handling_type: str
    route: str

    search_results: list[dict[str, Any]]
    context: str

    answer: str
    confidence: float
    sources: list[dict[str, Any]]

    llm_provider: str | None
    llm_model: str | None

    error: str | None