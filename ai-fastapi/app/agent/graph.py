from langgraph.graph import END, START, StateGraph

from app.agent.nodes import (
    build_context_node,
    classify_intent_node,
    confidence_node,
    generate_answer_node,
    handoff_node,
    retrieve_node,
    route_after_intent,
    static_response_node,
)
from app.agent.state import AgentState


def build_cs_agent_graph():
    builder = StateGraph(AgentState)

    builder.add_node("classify_intent", classify_intent_node)
    builder.add_node("static_response", static_response_node)
    builder.add_node("handoff", handoff_node)
    builder.add_node("retrieve", retrieve_node)
    builder.add_node("build_context", build_context_node)
    builder.add_node("generate_answer", generate_answer_node)
    builder.add_node("confidence", confidence_node)

    builder.add_edge(START, "classify_intent")

    builder.add_conditional_edges(
        "classify_intent",
        route_after_intent,
        {
            "static_response": "static_response",
            "handoff": "handoff",
            "rag": "retrieve",
        },
    )

    builder.add_edge("static_response", END)
    builder.add_edge("handoff", END)

    builder.add_edge("retrieve", "build_context")
    builder.add_edge("build_context", "generate_answer")
    builder.add_edge("generate_answer", "confidence")
    builder.add_edge("confidence", END)

    return builder.compile()