# pii-service/ — FastAPI PII Shield 설계

## 1. 역할 정의

`pii-service/`는 개인정보 탐지·마스킹 전용 FastAPI 서버다.  
이 서비스는 LLM을 호출하지 않는다.  
모든 고객 메시지는 Agent Runtime 또는 RAG로 전달되기 전에 반드시 이 서비스를 통과해야 한다.

핵심 목적:

```text
고객 원문 → PII Shield → masked_message → Agent/LLM/RAG
```

---

## 2. 가장 중요한 원칙

### 2.1 LLM에 원문 개인정보를 보내지 않는다

금지:

```text
고객 원문 → LLM → 마스킹
```

허용:

```text
고객 원문 → PII Shield → masked_message → LLM
```

### 2.2 PII Shield 장애 시 fail-closed

FastAPI PII가 실패하면 backend는 LLM 호출을 중단해야 한다.

정책:

| 상황 | 처리 |
|---|---|
| PII 정상 | masked_message 반환 |
| PII timeout | 재시도 |
| PII 장애 | LLM 호출 차단 |
| 고위험 개인정보 탐지 | 상담원 전환 또는 안전 안내 |

### 2.3 FastAPI는 원문을 저장하지 않는다

FastAPI는 stateless하게 동작한다.

금지:

- 요청 body 로그 저장
- 원문 DB 저장
- 원문 파일 저장
- value 포함 debug 로그

허용:

- 처리 latency metric
- entity type count metric
- error count metric

---

## 3. 폴더 구조

```text
pii-service/
├─ app/
│  ├─ main.py
│  ├─ core/
│  ├─ api/
│  ├─ schemas/
│  ├─ services/
│  ├─ recognizers/
│  ├─ validators/
│  ├─ dictionaries/
│  ├─ nlp/
│  └─ tests/
├─ pyproject.toml
├─ uv.lock
├─ Dockerfile
└─ README.md
```

---

## 4. API 설계

## 4.1 GET /health

PII 서비스 상태 확인.

응답:

```json
{
  "status": "ok",
  "service": "pii-service"
}
```

---

## 4.2 POST /pii/mask

개인정보를 탐지하고 마스킹한 텍스트를 반환한다.

요청:

```json
{
  "trace_id": "trc_001",
  "tenant_id": "mall_001",
  "text": "010-1234-5678로 연락주세요. 주문번호 20260509-1234 확인해주세요.",
  "language": "ko",
  "custom_patterns": [
    {
      "entity_type": "ORDER_ID",
      "pattern": "[0-9]{8}-[0-9]{4}"
    }
  ],
  "options": {
    "mask_name": true,
    "mask_phone": true,
    "mask_address": true,
    "mask_order_id": true
  }
}
```

응답:

```json
{
  "trace_id": "trc_001",
  "masked_text": "[PHONE_1]로 연락주세요. 주문번호 [ORDER_ID_1] 확인해주세요.",
  "has_pii": true,
  "risk_level": "low",
  "entities": [
    {
      "type": "PHONE",
      "value": "010-1234-5678",
      "mask": "[PHONE_1]",
      "start": 0,
      "end": 13,
      "confidence": 0.99,
      "detector": "regex"
    }
  ]
}
```

주의:

- 응답에는 backend 암호화 저장을 위해 원본 value가 포함될 수 있다.
- FastAPI는 이 value를 로그로 남기면 안 된다.
- backend는 value를 받자마자 암호화 또는 Vault reference로 저장한다.

---

## 4.3 POST /pii/detect

마스킹하지 않고 탐지만 수행한다.

용도:

- 관리자 테스트
- 고객사 custom pattern 검증
- PII 정책 점검

---

## 4.4 POST /pii/test-pattern

고객사별 주문번호/회원번호/송장번호 패턴 테스트.

---

## 5. 탐지 대상

## 5.1 MVP 탐지 대상

| Entity | 예시 | 방식 |
|---|---|---|
| PHONE | 010-1234-5678 | Regex |
| EMAIL | test@example.com | Regex |
| RRN | 950101-1234567 | Regex + format validation |
| CARD | 1234-5678-9012-3456 | Regex + Luhn |
| ACCOUNT | 국민 123456-01-123456 | Regex + context |
| ORDER_ID | 20260509-1234 | Tenant pattern |
| TRACKING_NO | 123456789012 | Context + numeric pattern |
| DELIVERY_SECRET | 공동현관 비번 1234 | Context |
| URL | https://... | Regex |
| IP | 127.0.0.1 | Regex |

## 5.2 2차 고도화 대상

| Entity | 방식 |
|---|---|
| NAME | Korean NER + context |
| ADDRESS | 행정구역 사전 + context + NER |
| BANK | 은행명 사전 |
| COURIER | 택배사 사전 |
| MEMBER_ID | tenant custom pattern |
| BUSINESS_NO | regex + checksum |
| SENSITIVE_PHRASE | keyword + context |

---

## 6. 내부 처리 파이프라인

```text
1. Request validation
2. Text normalization
3. Regex recognizers
4. Checksum validators
5. Context recognizers
6. Tenant custom patterns
7. Korean NLP/NER recognizers
8. Entity overlap merge
9. Mask token generation
10. Risk level calculation
11. Response generation
```

---

## 7. recognizers/ 설계

```text
recognizers/
├─ base.py
├─ phone_recognizer.py
├─ email_recognizer.py
├─ rrn_recognizer.py
├─ card_recognizer.py
├─ account_recognizer.py
├─ order_id_recognizer.py
├─ tracking_no_recognizer.py
├─ delivery_secret_recognizer.py
├─ url_ip_recognizer.py
├─ name_recognizer.py
└─ address_recognizer.py
```

모든 recognizer는 공통 인터페이스를 따른다.

```python
class BaseRecognizer:
    entity_type: str

    def recognize(self, text: str, context: dict) -> list[DetectedEntity]:
        ...
```

---

## 8. Entity overlap 처리

예시:

```text
부산 동구 초량동 123-4
```

탐지 결과:

```text
ADDRESS: 부산 동구 초량동 123-4
NUMBER: 123-4
```

처리 원칙:

1. 더 긴 entity 우선
2. confidence 높은 entity 우선
3. 민감도 높은 entity 우선
4. ADDRESS 내부 숫자는 별도 NUMBER로 중복 마스킹하지 않음

---

## 9. Risk level 설계

| risk_level | 조건 |
|---|---|
| low | 전화번호, 이메일, 주문번호 등 일반 개인정보 |
| medium | 주소, 계좌번호, 공동현관 비밀번호 |
| high | 주민등록번호, 카드번호, 개인정보 유출 주장, 법적 표현 |

High risk 처리:

```text
PII Shield → high 반환
↓
Backend → AI 단독 답변 제한
↓
Handoff 또는 안전 템플릿 응답
```

---

## 10. 보안 요구사항

| 요구사항 | 설명 |
|---|---|
| 요청 body 로그 금지 | 원문 개인정보 로그 유출 방지 |
| 응답 value 로그 금지 | 탐지된 개인정보 로그 방지 |
| 내부망 배포 | 외부 직접 노출 금지 |
| API Key 또는 mTLS | backend와 통신 인증 |
| timeout 짧게 설정 | 장애 전파 방지 |
| stateless | 원문 저장 금지 |
| fail-closed | 장애 시 LLM 호출 차단 |

---

## 11. MVP 개발 순서

1. FastAPI 프로젝트 생성
2. `/health` 구현
3. `/pii/mask` 구현
4. PHONE recognizer
5. EMAIL recognizer
6. RRN recognizer
7. CARD recognizer + Luhn
8. ORDER_ID recognizer
9. DELIVERY_SECRET recognizer
10. Entity merge
11. Mask token 생성
12. risk_level 계산
13. 단위 테스트 작성
14. backend 연동

---

## 12. 완료 기준

MVP 완료 기준:

```text
1. 전화번호/이메일/주민번호/카드번호/주문번호/공동현관 비번을 탐지한다.
2. 탐지된 값은 [PHONE_1] 같은 token으로 치환된다.
3. 응답에 masked_text와 entities가 포함된다.
4. 원문은 FastAPI에 저장되지 않는다.
5. backend가 해당 결과를 받아 raw는 암호화 저장하고 masked_message만 Agent에 전달한다.
```
