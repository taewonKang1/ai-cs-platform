# LangGraph Agent Transition Plan

## Current Flow
ask_rag()
- classify_intent()
- should_handoff()
- search_similar_chunks()
- generate_llm_answer()
- calculate_answer_confidence()

## Target Nodes
- classify_intent_node
- route_node
- static_response_node
- handoff_node
- retrieve_node
- build_context_node
- generate_answer_node
- confidence_node
- final_response_node

## Migration Strategy
1. Keep existing service functions.
2. Add app/agent package.
3. Build graph using service functions.
4. Add new endpoint /api/ai/agent/ask for testing.
5. Compare output with /api/ai/rag/ask.
6. Replace ask_rag internals after stable.