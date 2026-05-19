"""
Tests for agents
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock

from app.agents.triage_agent import TriageAgent
from app.agents.rag_agent import RAGAgent
from app.agents.main_agent import MainAgent
from app.main import app
from app.rag.store_factory import get_vector_store, reset_vector_store_for_tests
from app.rag.vector_store import VectorStore
from app.schemas.agent import AgentExecuteRequest


class TestTriageAgent:
    """Test cases for TriageAgent"""

    @pytest.mark.asyncio
    async def test_execute_basic(self):
        """Test basic triage execution"""
        mock_client = AsyncMock()
        mock_client.generate_json.return_value = {"intent": "GENERAL_INQUIRY", "sub_intent": None, "confidence": 0.8, "emotion": None, "risk": None, "priority": "MEDIUM", "decision": {"answer_allowed": True, "handoff_required": False, "compensation_check_required": False, "rag_required": True, "grounding_check_required": False}, "agent_route": ["RAG_ANSWER_AGENT"]}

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
        mock_vs.vector_search.return_value = [{
            "content": "test content",
            "metadata": {
                "doc_id": "doc_1",
                "chunk_id": "chunk_1",
                "visibility": "customer_public",
            },
            "score": 0.9,
        }]
        mock_vs.documents_for_tenant.return_value = [{
            "content": "test content",
            "metadata": {
                "doc_id": "doc_1",
                "chunk_id": "chunk_1",
                "visibility": "customer_public",
            },
        }]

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

    @pytest.mark.asyncio
    async def test_execute_without_results_does_not_call_llm(self):
        """RAG should not generate an answer without evidence."""
        mock_client = AsyncMock()

        mock_vs = AsyncMock()
        mock_vs.vector_search.return_value = []
        mock_vs.documents_for_tenant.return_value = []

        agent = RAGAgent(vector_store=mock_vs, llm_client=mock_client)

        result = await agent.execute(
            trace_id="test",
            tenant_id="test",
            conversation_id="test",
            masked_message="Question",
            intent="GENERAL",
            feature_flags={},
        )

        mock_client.generate.assert_not_called()
        assert result["confidence"] == 0.0
        assert result["sources"] == []

    @pytest.mark.asyncio
    async def test_hybrid_retrieval_finds_keyword_document(self):
        """Hybrid RAG should use lexical matching for exact policy terms."""
        vector_store = VectorStore()
        await vector_store.add_document(
            "Refund policy: refunds are available within 7 days after product receipt.",
            metadata={
                "tenant_id": "mall_001",
                "doc_id": "refund_policy_v12",
                "chunk_id": "chunk_003",
                "visibility": "customer_public",
                "approved": True,
            },
        )
        await vector_store.add_document(
            "Shipping usually takes 2-3 business days.",
            metadata={
                "tenant_id": "mall_001",
                "doc_id": "shipping_policy_v4",
                "chunk_id": "chunk_001",
                "visibility": "customer_public",
                "approved": True,
            },
        )

        mock_client = AsyncMock()
        mock_client.generate.return_value = "Refunds are available within 7 days."

        agent = RAGAgent(vector_store=vector_store, llm_client=mock_client)
        result = await agent.execute(
            trace_id="test",
            tenant_id="mall_001",
            conversation_id="test",
            masked_message="refund policy",
            intent="REFUND_REQUEST",
            feature_flags={},
        )

        assert result["retrieval_grade"]["label"] in {"correct", "ambiguous"}
        assert result["sources"][0]["metadata"]["doc_id"] == "refund_policy_v12"


class TestMainAgent:
    """Test cases for MainAgent orchestration."""

    @pytest.mark.asyncio
    async def test_execute_returns_backend_contract_shape(self):
        """MainAgent should return the top-level backend DTO fields."""
        triage_agent = AsyncMock()
        triage_agent.execute.return_value = {
            "intent": "REFUND_REQUEST",
            "sub_intent": None,
            "confidence": 0.85,
            "emotion": {"level": "LOW"},
            "risk": {"level": "MEDIUM", "types": ["FINANCIAL"]},
            "priority": "HIGH",
            "decision": {
                "answer_allowed": True,
                "handoff_required": False,
                "compensation_check_required": False,
                "rag_required": True,
                "grounding_check_required": True,
            },
            "agent_route": ["RAG_ANSWER_AGENT", "EVIDENCE_VALIDATION_AGENT"],
        }

        rag_agent = AsyncMock()
        rag_agent.execute.return_value = {
            "answer": "Refunds are reviewed against the approved policy.",
            "confidence": 0.8,
            "sources": [{
                "content": "Refund policy",
                "metadata": {
                    "doc_id": "refund_policy_v12",
                    "chunk_id": "chunk_003",
                    "policy_version": "v12",
                    "visibility": "customer_public",
                },
                "score": 0.82,
            }],
            "evidence_score": 0.82,
        }

        agent = MainAgent(triage_agent=triage_agent, rag_agent=rag_agent)
        response = await agent.execute(AgentExecuteRequest(
            traceId="trc_001",
            tenantId="mall_001",
            conversationId="conv_001",
            maskedMessage="Can I get a refund for {{ORDER_ID_1}}?",
            featureFlags={"rag_answer": True, "order_read_tool": True},
        ))
        payload = response.model_dump(by_alias=True)

        assert payload["traceId"] == "trc_001"
        assert payload["intent"] == "REFUND_REQUEST"
        assert payload["answerAllowed"] is True
        assert payload["handoffRequired"] is False
        assert payload["evidence"][0]["doc_id"] == "refund_policy_v12"
        assert payload["toolPlan"][0]["tool"] == "order_status_lookup"
        assert payload["toolPlan"][0]["execution_owner"] == "spring_boot_tool_gateway"
        assert "idempotency_key" in payload["toolPlan"][0]
        assert "agent_route" in payload["usage"]

    @pytest.mark.asyncio
    async def test_execute_handoffs_when_evidence_is_missing(self):
        """Missing evidence should block customer-facing AI answers."""
        triage_agent = AsyncMock()
        triage_agent.execute.return_value = {
            "intent": "REFUND_REQUEST",
            "sub_intent": None,
            "confidence": 0.65,
            "emotion": None,
            "risk": {"level": "MEDIUM", "types": ["FINANCIAL"]},
            "priority": "HIGH",
            "decision": {
                "answer_allowed": True,
                "handoff_required": False,
                "compensation_check_required": False,
                "rag_required": True,
                "grounding_check_required": True,
            },
            "agent_route": ["RAG_ANSWER_AGENT", "EVIDENCE_VALIDATION_AGENT"],
        }

        rag_agent = AsyncMock()
        rag_agent.execute.return_value = {
            "answer": "I cannot verify this.",
            "confidence": 0.0,
            "sources": [],
            "evidence_score": 0.0,
        }

        agent = MainAgent(triage_agent=triage_agent, rag_agent=rag_agent)
        response = await agent.execute(AgentExecuteRequest(
            traceId="trc_002",
            tenantId="mall_001",
            conversationId="conv_001",
            maskedMessage="Can I get a refund?",
            featureFlags={"rag_answer": True, "handoff_summary": True},
        ))
        payload = response.model_dump(by_alias=True)

        assert payload["answerAllowed"] is False
        assert payload["handoffRequired"] is True
        assert payload["evidence"] == []
        assert payload["usage"]["validation_issues"][0]["code"] == "no_evidence"
        assert "handoff_summary" in payload["usage"]

    @pytest.mark.asyncio
    async def test_execute_fail_closed_when_unmasked_pii_enters_runtime(self):
        """Raw PII should stop before any LLM/RAG processing."""
        triage_agent = AsyncMock()
        rag_agent = AsyncMock()
        agent = MainAgent(triage_agent=triage_agent, rag_agent=rag_agent)

        response = await agent.execute(AgentExecuteRequest(
            traceId="trc_pii",
            tenantId="mall_001",
            conversationId="conv_001",
            maskedMessage="010-1234-5678로 연락주세요",
            featureFlags={"rag_answer": True},
        ))
        payload = response.model_dump(by_alias=True)

        triage_agent.execute.assert_not_called()
        rag_agent.execute.assert_not_called()
        assert payload["handoffRequired"] is True
        assert payload["usage"]["handoff_reason"] == "unmasked_pii_detected"


class TestAgentApi:
    """Test cases for the FastAPI agent endpoint."""

    def setup_method(self):
        reset_vector_store_for_tests()

    def teardown_method(self):
        reset_vector_store_for_tests()

    def test_execute_endpoint_accepts_backend_contract(self):
        """Endpoint should accept camelCase and return camelCase DTO fields."""
        client = TestClient(app)

        response = client.post(
            "/api/v1/agents/execute",
            json={
                "traceId": "trc_api",
                "tenantId": "mall_001",
                "conversationId": "conv_001",
                "maskedMessage": "Can I get a refund for {{ORDER_ID_1}}?",
                "featureFlags": {"rag_answer": True, "order_read_tool": True},
            },
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["traceId"] == "trc_api"
        assert "answerAllowed" in payload
        assert "handoffRequired" in payload
        assert "toolPlan" in payload

    def test_knowledge_index_endpoint_indexes_approved_documents(self):
        """Knowledge indexing should populate the configured vector store."""
        client = TestClient(app)

        response = client.post(
            "/api/v1/knowledge/documents/index",
            json={
                "traceId": "trc_index",
                "tenantId": "mall_001",
                "documents": [
                    {
                        "docId": "refund_policy_v12",
                        "title": "Refund Policy",
                        "docType": "REFUND_POLICY",
                        "policyVersion": "v12",
                        "visibility": "customer_public",
                        "approved": True,
                        "content": (
                            "Refund policy: refunds are available within 7 days "
                            "after product receipt."
                        ),
                    }
                ],
                "chunking": {"maxChars": 400, "overlapChars": 40},
            },
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["indexedDocuments"] == 1
        assert payload["indexedChunks"] == 1
        assert payload["skippedDocuments"] == 0

    @pytest.mark.asyncio
    async def test_indexed_document_is_available_to_rag(self):
        """Indexed documents should be searchable by the RAG pipeline."""
        client = TestClient(app)
        index_response = client.post(
            "/api/v1/knowledge/documents/index",
            json={
                "traceId": "trc_index_rag",
                "tenantId": "mall_001",
                "documents": [
                    {
                        "docId": "exchange_policy_v3",
                        "title": "Exchange Policy",
                        "docType": "EXCHANGE_POLICY",
                        "policyVersion": "v3",
                        "visibility": "customer_public",
                        "approved": True,
                        "content": (
                            "Exchange policy: exchanges are available within "
                            "14 days for unused products."
                        ),
                    }
                ],
            },
        )

        assert index_response.status_code == 200

        mock_client = AsyncMock()
        mock_client.generate.return_value = "Exchanges are available within 14 days."
        agent = RAGAgent(vector_store=get_vector_store(), llm_client=mock_client)

        result = await agent.execute(
            trace_id="test",
            tenant_id="mall_001",
            conversation_id="test",
            masked_message="exchange policy",
            intent="EXCHANGE_REQUEST",
            feature_flags={},
        )

        assert result["sources"][0]["metadata"]["doc_id"] == "exchange_policy_v3"
