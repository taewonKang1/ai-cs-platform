"""
Tests for agents
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.agents.triage_agent import TriageAgent
from app.agents.rag_agent import RAGAgent


class TestTriageAgent:
    """Test cases for TriageAgent"""

    @pytest.mark.asyncio
    async def test_execute_basic(self):
        """Test basic triage execution"""
        mock_client = AsyncMock()
        mock_client.generate.return_value = '{"intent": "GENERAL_INQUIRY", "sub_intent": null, "confidence": 0.8, "emotion": null, "risk": null, "priority": "MEDIUM", "decision": {"answer_allowed": true, "handoff_required": false, "compensation_check_required": false, "rag_required": true, "grounding_check_required": false}, "agent_route": ["RAG_ANSWER_AGENT"]}'

        agent = TriageAgent(llm_client=mock_client)

        result = await agent.execute(
            trace_id="test",
            tenant_id="test",
            conversation_id="test",
            masked_message="Hello",
            feature_flags={},
        )

        assert result["intent"] == "GENERAL_INQUIRY"
        assert result["confidence"] == 0.8


class TestRAGAgent:
    """Test cases for RAGAgent"""

    @pytest.mark.asyncio
    async def test_execute_with_results(self):
        """Test RAG execution with search results"""
        mock_client = AsyncMock()
        mock_client.generate.return_value = "This is an answer"

        mock_vs = AsyncMock()
        mock_vs.search.return_value = [{"content": "test content"}]

        agent = RAGAgent(vector_store=mock_vs, llm_client=mock_client)

        result = await agent.execute(
            trace_id="test",
            tenant_id="test",
            conversation_id="test",
            masked_message="Question",
            intent="GENERAL",
            feature_flags={},
        )

        assert "answer" in result
        assert result["confidence"] > 0