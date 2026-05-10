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
        "language": "ko"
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
        "language": "ko"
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
        "language": "ko"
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
        "language": "ko"
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert data["has_pii"] is True
    assert "[NAME_1]" in data["masked_text"]
    assert any(entity["type"] == "NAME" for entity in data["entities"])