# pii-service

FastAPI 기반 개인정보 탐지 및 마스킹 서비스입니다. 고객 원문이 Agent, LLM, RAG로 전달되기 전에 이 서비스를 먼저 통과시키는 것을 전제로 합니다.

```text
고객 원문 -> PII Shield -> masked_text -> Agent/LLM/RAG
```

이 서비스는 LLM을 호출하지 않습니다. 정규식, checksum, 한국 도메인 사전, 한국어 NLP 보조 문맥 분석, high-recall 재검사를 조합해 개인정보를 찾고 span 기준으로 마스킹합니다.

## 핵심 원칙

- LLM에 원문 개인정보를 보내지 않습니다.
- FastAPI는 원문을 저장하지 않는 stateless 서비스로 동작합니다.
- 요청 body, 탐지 entity value, debug 응답을 운영 로그에 남기지 않아야 합니다.
- `/mask` 후에도 의심 PII가 남으면 `failed_closed: true`로 응답합니다.
- backend는 `failed_closed: true`일 때 LLM 호출을 차단해야 합니다.

## 폴더 구조

```text
pii-service/
├─ app/
│  ├─ main.py
│  ├─ api/
│  │  └─ routes.py
│  ├─ core/
│  │  └─ config.py
│  ├─ dictionaries/
│  │  ├─ korean_names.py
│  │  └─ korean_pii.py
│  ├─ nlp/
│  │  └─ korean_context.py
│  ├─ recognizers/
│  │  ├─ base.py
│  │  ├─ context.py
│  │  ├─ registry.py
│  │  ├─ phone_recognizer.py
│  │  ├─ email_recognizer.py
│  │  ├─ rrn_recognizer.py
│  │  ├─ card_recognizer.py
│  │  ├─ name_recognizer.py
│  │  ├─ address_recognizer.py
│  │  ├─ financial_recognizers.py
│  │  ├─ identity_recognizers.py
│  │  ├─ commerce_recognizers.py
│  │  └─ high_recall_recognizer.py
│  ├─ schemas/
│  │  └─ pii.py
│  ├─ services/
│  │  └─ pii_service.py
│  └─ tests/
│     └─ test_main.py
├─ pyproject.toml
├─ uv.lock
├─ Dockerfile
└─ README.md
```

## 실행

이 프로젝트는 `uv` 기준으로 실행합니다.

```bash
uv sync
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

콘솔 스크립트로도 실행할 수 있습니다.

```bash
uv run pii-service
```

Swagger:

```text
http://localhost:8000/docs
```

테스트 및 점검:

```bash
uv run pytest
uv run mypy app
uv run black --check app
uv run isort --check-only app
uv run python -m compileall app
```

환경변수는 `PII_SERVICE_` prefix를 사용합니다.

```bash
PII_SERVICE_DEBUG=false
PII_SERVICE_HOST=0.0.0.0
PII_SERVICE_PORT=8000
PII_SERVICE_MAX_TEXT_LENGTH=10000
```

## API

모든 PII API는 `/api/v1` prefix를 사용합니다.

### GET /health

서비스 상태 확인입니다.

```json
{
  "status": "ok",
  "service": "pii-service"
}
```

### POST /api/v1/pii/mask

개인정보를 탐지하고 마스킹한 텍스트를 반환합니다.

요청:

```json
{
  "trace_id": "mask_001",
  "tenant_id": "test_tenant",
  "text": "저는 김철수입니다. 연락처는 010-1234-5678이고 공동현관 비번은 1234입니다.",
  "language": "ko",
  "custom_patterns": [
    {
      "entity_type": "ORDER_ID",
      "pattern": "[A-Z0-9]{8}-[0-9]{4}"
    }
  ],
  "options": {
    "mask_name": true,
    "mask_phone": true,
    "mask_delivery_secret": true
  }
}
```

응답:

```json
{
  "trace_id": "mask_001",
  "masked_text": "저는 [NAME_1]입니다. 연락처는 [PHONE_1]이고 공동현관 비번은 [DELIVERY_SECRET_1]입니다.",
  "has_pii": true,
  "risk_level": "high",
  "entities": [
    {
      "type": "PHONE",
      "value": "010-1234-5678",
      "mask": "[PHONE_1]",
      "start": 14,
      "end": 27,
      "confidence": 0.99,
      "detector": "regex",
      "stage": "stage1_strong_pattern",
      "reason": "accepted_for_masking"
    }
  ],
  "failed_closed": false,
  "residual_entities": []
}
```

응답의 `value`는 backend가 암호화 저장하거나 Vault reference로 바꾸기 위한 값입니다. 운영 로그에는 남기면 안 됩니다.

### POST /api/v1/pii/detect

마스킹 없이 탐지만 수행합니다. 응답 entity의 `value`는 `null`로 내려가며, 어떤 타입이 탐지됐는지 확인하는 용도입니다.

```json
{
  "trace_id": "detect_001",
  "tenant_id": "test_tenant",
  "text": "이메일은 user@example.com 입니다.",
  "language": "ko"
}
```

### POST /api/v1/pii/test-pattern

고객사별 custom regex를 실제 마스킹 전에 검증합니다.

```json
{
  "tenant_id": "test_tenant",
  "entity_type": "CUSTOM",
  "pattern": "TICKET-[0-9]{8}",
  "test_text": "문의번호는 TICKET-20260513 입니다."
}
```

응답:

```json
{
  "matches": ["TICKET-20260513"],
  "valid": true,
  "error": null
}
```

보호 정책:

- 빈 패턴은 거부합니다.
- `.*?`, `^`, `(?=.)`처럼 빈 문자열을 매칭할 수 있는 zero-width 패턴은 거부합니다.
- 기본 `min_length`는 2입니다. `.`처럼 문자 1개씩 잡는 패턴은 기본적으로 마스킹하지 않습니다.
- custom pattern 매칭은 최대 100개까지만 사용합니다.
- 마스킹 후 2차 residual 검사에는 custom pattern을 다시 적용하지 않습니다. 생성된 `[PHONE_1]`, `[CUSTOM_1]` 같은 마스크 토큰이 재마스킹되는 것을 막기 위함입니다.

### POST /api/v1/pii/debug/nlp

Swagger에서 NLP 및 recognizer 처리 과정을 확인하기 위한 디버그 API입니다.

```json
{
  "trace_id": "debug_001",
  "tenant_id": "test_tenant",
  "text": "저는 김철수입니다. 연락처는 010-1234-5678입니다.",
  "language": "ko",
  "include_tokens": true,
  "options": {
    "mode": "paranoid"
  }
}
```

응답에서 확인할 수 있는 항목:

- `nlp_engine`: `kiwipiepy` 또는 `regex_fallback`
- `tokens`: 한국어 토큰, 품사 태그, start/end
- `recognizers`: recognizer별 활성화 여부, skip reason, raw entity
- `raw_entities`: confidence filter 전 후보
- `filtered_out_entities`: threshold 때문에 탈락한 후보와 reason
- `merged_out_entities`: overlap merge에서 탈락한 후보와 reason
- `final_entities`: 실제 마스킹에 사용될 최종 entity
- `masked_preview`: final entity 기준 미리보기
- `risk_level`: final entity 기준 위험도

운영 로그에 debug 응답 전문을 남기지 마세요. debug 응답에는 후보 value가 포함됩니다.

## 탐지 대상

현재 기본 recognizer registry에 포함된 entity입니다.

| Entity | 예시 | 방식 |
|---|---|---|
| PHONE | 010-1234-5678 | 한국 전화번호 regex |
| EMAIL | user@example.com | email regex |
| RRN | 950101-1234567 | 주민등록번호 regex + format validation |
| CARD | 4111-1111-1111-1111 | 카드번호 regex + Luhn |
| BUSINESS_NO | 220-81-62517 | 사업자등록번호 regex + checksum |
| PASSPORT | M12345678 | 여권번호 regex |
| DRIVER_LICENSE | 12-34-567890-12 | 운전면허번호 regex |
| ACCOUNT | 농협 302-1234-5678-90 | 계좌형 숫자 + 은행/계좌 문맥 |
| BANK | 국민은행 | 은행명 사전 + 입금/환불/계좌 문맥 |
| TRACKING_NO | 123456789012 | 10~14자리 숫자 + 송장/택배 문맥 |
| ORDER_ID | 20260509-1234 | 주문번호 label + identifier |
| MEMBER_ID | MBR-KR-123456 | 회원/고객번호 label + identifier |
| KAKAO_ID | cs_user | 카카오톡 ID label + identifier |
| DELIVERY_SECRET | 공동현관 비번 1234 | 현관/도어락/비밀번호 문맥 |
| ADDRESS | 서울 강남구 테헤란로 123 | 주소 패턴 + 주소 문맥 |
| NAME | 김철수 | 한국어 이름 후보 + 문맥/NLP 보정 |
| SENSITIVE_NUMBER | 123456 | paranoid mode 숫자 의심 패턴 |

## 내부 처리 파이프라인

```text
1. request text 길이 검증
2. 기본 recognizer 실행
3. options.mode=paranoid 또는 options.paranoid=true면 high-recall recognizer 추가 실행
4. tenant custom_patterns 검증 및 실행
5. confidence threshold 적용
6. 겹치는 entity 병합
7. span 기준 마스킹 토큰 생성
8. masked_text를 paranoid mode로 2차 검사
9. 잔여 PII가 있으면 추가 마스킹 후 failed_closed=true
10. risk_level 계산
11. response 반환
```

### Stage 구분

| Stage | 역할 |
|---|---|
| stage1_strong_pattern | 강한 정규식, checksum, format validation |
| stage2_korean_domain_dictionary | 한국 도메인 사전과 label/context |
| stage4_high_recall_context | paranoid mode용 high-recall 의심 패턴 |

`stage3` 한국어 NLP/NER 성격의 처리는 현재 별도 모델 inference가 아니라 `kiwipiepy` 토큰화와 문맥 보정 방식으로 사용합니다. `kiwipiepy` import에 실패하면 `regex_fallback` 토큰화로 서비스는 계속 동작합니다.

## 한국어 NLP 사용 방식

`app/nlp/korean_context.py`의 `KoreanContextAnalyzer`가 공통 NLP helper입니다.

- `kiwipiepy`가 있으면 Kiwi 토큰과 POS tag를 사용합니다.
- 로딩 실패 시 정규식 fallback 토큰화를 사용합니다.
- `has_keyword`, `has_left_keyword`, `has_right_keyword`로 주변 문맥을 확인합니다.
- `is_noun_like`로 이름 후보가 명사형 후보인지 보조 판단합니다.

`NameRecognizer`는 단순히 흔한 성씨를 모두 마스킹하지 않습니다.

- 앞 문맥: `이름`, `성명`, `수령인`, `주문자`, `예금주`, `담당자`, `저는` 등
- 뒤 문맥: `님`, `씨`, `입니다`, `이에요`, `예요` 등
- 제외 문맥: `상품명`, `제품명`, `주문번호`, `주소`, `배송지`, `카드`, `은행`, `고객센터` 등

## Paranoid Mode

`options.mode`를 `paranoid` 또는 `high_recall`로 주거나 `options.paranoid=true`를 주면 high-recall recognizer가 켜집니다.

```json
{
  "trace_id": "mask_002",
  "tenant_id": "test_tenant",
  "text": "제 번호는 공일공 일이삼사 오육칠팔입니다.",
  "language": "ko",
  "options": {
    "mode": "paranoid"
  }
}
```

paranoid mode는 다음과 같은 누락 케이스를 보완합니다.

- `공일공 일이삼사 오육칠팔`처럼 한글로 쓴 전화번호
- `번호`, `계좌`, `송장`, `주문`, `회원`, `고객`, `인증`, `비밀번호`, `비번` 주변의 긴 숫자

기본 `/mask`는 1차 마스킹 후 자동으로 masked_text를 paranoid mode로 재검사합니다. 이때 남은 PII가 발견되면 `failed_closed=true`로 응답합니다.

## 마스킹 방식

마스킹은 문자열 replace가 아니라 entity의 `start`, `end` span을 기준으로 수행합니다. 같은 값이 여러 번 나오거나 일부가 겹치는 경우에도 의도한 위치만 치환하기 위함입니다.

토큰 예시:

```text
[PHONE_1]
[NAME_1]
[ADDRESS_1]
[DELIVERY_SECRET_1]
```

겹치는 entity는 다음 기준으로 병합합니다.

1. 더 긴 entity 우선
2. confidence 높은 entity 우선
3. 민감도 높은 entity 우선

예를 들어 주소 내부 숫자가 별도 숫자 entity로 잡히더라도 ADDRESS가 우선됩니다.

## Risk Level

| risk_level | 조건 |
|---|---|
| none | 최종 entity 없음 |
| low | PHONE, EMAIL, NAME 등 일반 PII |
| medium | ADDRESS, BANK, TRACKING_NO, ORDER_ID, MEMBER_ID, KAKAO_ID, SENSITIVE_NUMBER |
| high | RRN, CARD, ACCOUNT, BUSINESS_NO, PASSPORT, DRIVER_LICENSE, DELIVERY_SECRET 또는 failed_closed |

backend 권장 처리:

| 상황 | 처리 |
|---|---|
| `has_pii=false` | masked_text 그대로 LLM 전달 가능 |
| `risk_level=low` | masked_text만 LLM 전달 |
| `risk_level=medium` | 정책에 따라 상담원 전환 또는 제한 응답 |
| `risk_level=high` | AI 단독 답변 제한 권장 |
| `failed_closed=true` | LLM 호출 차단 |

## Options

entity별 마스킹을 끌 수 있습니다. 기본값은 모두 활성화입니다.

```json
{
  "options": {
    "mask_name": true,
    "mask_phone": true,
    "mask_email": true,
    "mask_address": true,
    "mask_rrn": true,
    "mask_card": true,
    "mask_account": true,
    "mask_bank": true,
    "mask_business_no": true,
    "mask_passport": true,
    "mask_driver_license": true,
    "mask_order_id": true,
    "mask_tracking_no": true,
    "mask_member_id": true,
    "mask_kakao_id": true,
    "mask_delivery_secret": true,
    "mask_sensitive_number": true
  }
}
```

## 보안 요구사항

| 요구사항 | 설명 |
|---|---|
| 요청 body 로그 금지 | 고객 원문 유출 방지 |
| 응답 entity value 로그 금지 | 탐지된 개인정보 유출 방지 |
| 내부망 배포 | 외부 직접 노출 금지 |
| API key 또는 mTLS | backend와 통신 인증 |
| 짧은 timeout | 장애 전파 방지 |
| stateless | 원문 저장 금지 |
| fail-closed | 장애 또는 잔여 PII 탐지 시 LLM 호출 차단 |

## 현재 검증 범위

테스트는 `app/tests/test_main.py`에 있습니다.

- health check
- Swagger/OpenAPI 노출
- PHONE, EMAIL, NAME, ADDRESS
- 한국 확장 식별자: ACCOUNT, BANK, BUSINESS_NO, PASSPORT, DRIVER_LICENSE, TRACKING_NO, ORDER_ID, MEMBER_ID, KAKAO_ID, DELIVERY_SECRET
- paranoid mode 한글 숫자 전화번호
- 마스킹 후 2차 residual 검사 및 fail-closed
- `/debug/nlp` 처리 단계 및 reason
- 빈 custom pattern, 문자 단위 custom pattern, 정상 custom pattern
- `/test-pattern` invalid pattern 검증
- 긴 숫자를 PHONE 일부로 잘라 잡지 않는 회귀 테스트

## 완료 기준

이 서비스가 완료된 상태로 보려면 다음을 만족해야 합니다.

```text
1. uv sync가 성공한다.
2. uv run pytest가 성공한다.
3. /docs와 /openapi.json이 정상 응답한다.
4. /api/v1/pii/mask가 masked_text를 반환한다.
5. /api/v1/pii/debug/nlp에서 NLP와 recognizer 처리 과정을 확인할 수 있다.
6. custom pattern이 빈 패턴/문자 단위 패턴으로 전체 문장을 마스킹하지 않는다.
7. failed_closed=true일 때 backend가 LLM 호출을 차단한다.
```
