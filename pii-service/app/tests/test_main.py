import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "pii-service"}


def test_mask_pii_phone(client):
    request_data = {
        "trace_id": "test_001",
        "tenant_id": "test_tenant",
        "text": "연락처는 010-1234-5678입니다.",
        "language": "ko",
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert data["trace_id"] == "test_001"
    assert data["has_pii"] is True
    assert "[PHONE_1]" in data["masked_text"]
    assert len(data["entities"]) > 0
    assert any(entity["type"] == "PHONE" for entity in data["entities"])


def test_mask_pii_no_pii(client):
    request_data = {
        "trace_id": "test_002",
        "tenant_id": "test_tenant",
        "text": "이것은 일반적인 텍스트입니다.",
        "language": "ko",
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert data["has_pii"] is False
    assert data["risk_level"] == "none"


def test_mask_pii_address(client):
    request_data = {
        "trace_id": "test_003",
        "tenant_id": "test_tenant",
        "text": "주소는 강남구 역삼동 123입니다.",
        "language": "ko",
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert data["has_pii"] is True
    assert "[ADDRESS_1]" in data["masked_text"]
    assert any(entity["type"] == "ADDRESS" for entity in data["entities"])


def test_mask_pii_name(client):
    request_data = {
        "trace_id": "test_004",
        "tenant_id": "test_tenant",
        "text": "김철수 님이 문의하셨습니다.",
        "language": "ko",
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert data["has_pii"] is True
    assert "[NAME_1]" in data["masked_text"]
    assert any(entity["type"] == "NAME" for entity in data["entities"])


def test_name_context_does_not_mask_common_words(client):
    request_data = {
        "trace_id": "test_005",
        "tenant_id": "test_tenant",
        "text": "이름 변경 방법과 상품명 김치만두 옵션을 알려주세요.",
        "language": "ko",
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert data["has_pii"] is False
    assert data["masked_text"] == request_data["text"]


def test_name_context_masks_self_intro(client):
    request_data = {
        "trace_id": "test_006",
        "tenant_id": "test_tenant",
        "text": "저는 김철수입니다. 연락처는 010-1234-5678입니다.",
        "language": "ko",
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert "[NAME_1]" in data["masked_text"]
    assert "[PHONE_1]" in data["masked_text"]
    assert any(
        entity["type"] == "NAME" and entity["value"] == "김철수"
        for entity in data["entities"]
    )


def test_mask_pii_road_address(client):
    request_data = {
        "trace_id": "test_007",
        "tenant_id": "test_tenant",
        "text": "배송지는 서울 강남구 테헤란로 123, 4층입니다.",
        "language": "ko",
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert "[ADDRESS_1]" in data["masked_text"]
    assert any(entity["type"] == "ADDRESS" for entity in data["entities"])


def test_detect_endpoint_returns_entities_without_values(client):
    request_data = {
        "trace_id": "test_008",
        "tenant_id": "test_tenant",
        "text": "이메일은 test@example.com 입니다.",
        "language": "ko",
    }

    response = client.post("/api/v1/pii/detect", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert data["has_pii"] is True
    assert data["entities"][0]["value"] is None
    assert data["entities"][0]["type"] == "EMAIL"


def test_debug_nlp_endpoint_returns_pipeline_steps(client):
    request_data = {
        "trace_id": "debug_001",
        "tenant_id": "test_tenant",
        "text": "저는 김철수입니다. 연락처는 010-1234-5678입니다.",
        "language": "ko",
    }

    response = client.post("/api/v1/pii/debug/nlp", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert data["trace_id"] == "debug_001"
    assert data["nlp_engine"] in {"kiwipiepy", "regex_fallback"}
    assert len(data["tokens"]) > 0
    assert any(
        result["recognizer"] == "NameRecognizer" for result in data["recognizers"]
    )
    assert any(entity["type"] == "NAME" for entity in data["final_entities"])
    assert any(entity["type"] == "PHONE" for entity in data["final_entities"])
    assert "[NAME_1]" in data["masked_preview"]
    assert "[PHONE_1]" in data["masked_preview"]
