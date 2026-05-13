# Tests PII service endpoints, recognizers, masking behavior, Swagger, and safety regressions.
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


def test_swagger_and_openapi_are_available(client):
    docs_response = client.get("/docs")
    openapi_response = client.get("/openapi.json")

    assert docs_response.status_code == 200
    assert "swagger-ui" in docs_response.text
    assert openapi_response.status_code == 200
    assert "/api/v1/pii/debug/nlp" in openapi_response.json()["paths"]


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


def test_mask_extended_korean_identifiers(client):
    request_data = {
        "trace_id": "test_009",
        "tenant_id": "test_tenant",
        "text": (
            "농협 계좌 302-1234-5678-90로 입금해주세요. "
            "사업자등록번호 220-81-62517, 여권번호 M12345678, "
            "운전면허번호 12-34-567890-12, 송장번호 123456789012, "
            "주문번호 20260509-1234, 회원번호 MBR-KR-123456, "
            "카톡 ID cs_user, 공동현관 비번 1234입니다."
        ),
        "language": "ko",
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    entity_types = {entity["type"] for entity in data["entities"]}
    assert {
        "BANK",
        "ACCOUNT",
        "BUSINESS_NO",
        "PASSPORT",
        "DRIVER_LICENSE",
        "TRACKING_NO",
        "ORDER_ID",
        "MEMBER_ID",
        "KAKAO_ID",
        "DELIVERY_SECRET",
    }.issubset(entity_types)
    assert "[ACCOUNT_1]" in data["masked_text"]
    assert "[DELIVERY_SECRET_1]" in data["masked_text"]
    assert data["failed_closed"] is False
    assert data["risk_level"] == "high"


def test_paranoid_mode_masks_spelled_phone_without_fail_closed(client):
    request_data = {
        "trace_id": "test_010",
        "tenant_id": "test_tenant",
        "text": "제 번호는 공일공 일이삼사 오육칠팔입니다.",
        "language": "ko",
        "options": {"mode": "paranoid"},
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert "[PHONE_1]" in data["masked_text"]
    assert data["failed_closed"] is False
    assert any(entity["type"] == "PHONE" for entity in data["entities"])


def test_second_pass_fail_closed_masks_residual_pii(client):
    request_data = {
        "trace_id": "test_011",
        "tenant_id": "test_tenant",
        "text": "제 번호는 공일공 일이삼사 오육칠팔입니다.",
        "language": "ko",
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert "[PHONE_1]" in data["masked_text"]
    assert data["failed_closed"] is True
    assert data["risk_level"] == "high"
    assert any(entity["type"] == "PHONE" for entity in data["residual_entities"])


def test_long_numeric_identifier_is_not_partially_masked_as_phone(client):
    request_data = {
        "trace_id": "test_012",
        "tenant_id": "test_tenant",
        "text": "샘플 값은 02020063901882입니다.",
        "language": "ko",
    }

    response = client.post("/api/v1/pii/detect", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert all(entity["type"] != "PHONE" for entity in data["entities"])


def test_debug_nlp_includes_filter_reason(client):
    request_data = {
        "trace_id": "debug_002",
        "tenant_id": "test_tenant",
        "text": "고객번호 123456 확인해주세요.",
        "language": "ko",
        "options": {"mode": "paranoid"},
    }

    response = client.post("/api/v1/pii/debug/nlp", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert any(entity["reason"] for entity in data["final_entities"])
    assert any(result["stage"] for result in data["recognizers"])


def test_empty_custom_pattern_does_not_mask_every_character(client):
    request_data = {
        "trace_id": "custom_001",
        "tenant_id": "test_tenant",
        "text": "오늘 날씨가 좋습니다.",
        "language": "ko",
        "custom_patterns": [{"entity_type": "CUSTOM", "pattern": ""}],
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert data["has_pii"] is False
    assert data["masked_text"] == request_data["text"]
    assert "[CUSTOM_" not in data["masked_text"]


def test_single_character_custom_pattern_is_ignored_by_default(client):
    request_data = {
        "trace_id": "custom_002",
        "tenant_id": "test_tenant",
        "text": "오늘 날씨가 좋습니다.",
        "language": "ko",
        "custom_patterns": [{"entity_type": "CUSTOM", "pattern": "."}],
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert data["has_pii"] is False
    assert data["masked_text"] == request_data["text"]
    assert "[CUSTOM_" not in data["masked_text"]


def test_valid_custom_pattern_still_masks_target_value(client):
    request_data = {
        "trace_id": "custom_003",
        "tenant_id": "test_tenant",
        "text": "외부 티켓 번호는 TICKET-20260512 입니다.",
        "language": "ko",
        "custom_patterns": [{"entity_type": "CUSTOM", "pattern": r"TICKET-\d{8}"}],
    }

    response = client.post("/api/v1/pii/mask", json=request_data)
    assert response.status_code == 200

    data = response.json()
    assert data["has_pii"] is True
    assert "[CUSTOM_1]" in data["masked_text"]
    assert "TICKET-20260512" not in data["masked_text"]


def test_test_pattern_rejects_empty_or_zero_width_patterns(client):
    for pattern in ("", r".*?"):
        response = client.post(
            "/api/v1/pii/test-pattern",
            json={
                "tenant_id": "test_tenant",
                "entity_type": "CUSTOM",
                "pattern": pattern,
                "test_text": "안녕하세요",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is False
        assert data["matches"] == []
        assert data["error"]
