# 02. API 계약 설계

## 1. 메시지 수신 API

```http
POST /api/v1/messages/ingest
```

요청:

```json
{
  "tenant_id": "mall_001",
  "channel": "WEB_CHAT",
  "external_customer_id": "cust_123",
  "conversation_id": "conv_001",
  "message": {
    "text": "주문번호 20260509-1234 환불 가능한가요?"
  }
}
```

응답:

```json
{
  "accepted": true,
  "trace_id": "trc_001",
  "conversation_id": "conv_001",
  "status": "PROCESSING",
  "reply": {
    "type": "AI_MESSAGE",
    "text": "환불 가능 여부를 확인하고 안내드릴게요."
  }
}
```

---

## 2. PII Mask API

```http
POST /pii/mask
```

요청:

```json
{
  "trace_id": "trc_001",
  "tenant_id": "mall_001",
  "text": "010-1234-5678로 연락주세요.",
  "language": "ko"
}
```

응답:

```json
{
  "trace_id": "trc_001",
  "masked_text": "[PHONE_1]로 연락주세요.",
  "has_pii": true,
  "risk_level": "low",
  "entities": [
    {
      "type": "PHONE",
      "value": "010-1234-5678",
      "mask": "[PHONE_1]",
      "confidence": 0.99,
      "detector": "regex"
    }
  ]
}
```

---

## 3. Agent Execute API

```http
POST /agent/execute
```

요청:

```json
{
  "trace_id": "trc_001",
  "tenant_id": "mall_001",
  "conversation_id": "conv_001",
  "masked_message": "주문번호 {{ORDER_ID_1}} 환불 가능한가요?",
  "feature_flags": {
    "rag_answer": true,
    "order_read_tool": true,
    "compensation_agent": false
  }
}
```

응답:

```json
{
  "trace_id": "trc_001",
  "intent": "REFUND_REQUEST",
  "risk_level": "MEDIUM",
  "priority": "HIGH",
  "answer_allowed": true,
  "handoff_required": false,
  "reply": "환불 가능 여부는 상품 수령일과 사용 여부에 따라 달라집니다.",
  "evidence": [
    {
      "doc_id": "refund_policy_v12",
      "chunk_id": "chunk_003",
      "score": 0.92
    }
  ],
  "tool_plan": [
    {
      "tool": "order_status_lookup",
      "mode": "READ",
      "approval_required": false
    }
  ],
  "usage": {
    "estimated_credits": 2.4,
    "latency_ms": 3100
  }
}
```

---

## 4. Knowledge Document API

```http
POST /api/v1/knowledge/documents
GET /api/v1/knowledge/documents
GET /api/v1/knowledge/documents/{documentId}
POST /api/v1/knowledge/documents/{documentId}/approve
POST /api/v1/knowledge/documents/{documentId}/index
```

---

## 5. Billing API

```http
GET /api/v1/billing/credits
GET /api/v1/billing/ledger
POST /api/v1/billing/credits/purchase
```

---

## 6. Approval API

```http
GET /api/v1/approvals
POST /api/v1/approvals/{approvalId}/approve
POST /api/v1/approvals/{approvalId}/reject
```

---

## 7. Tool Gateway API

Agent Runtime에서 직접 외부 API를 호출하지 않고 backend Tool Gateway를 통해 요청한다.

```http
POST /api/v1/tools/execute
```

요청:

```json
{
  "trace_id": "trc_001",
  "tenant_id": "mall_001",
  "tool": "order_status_lookup",
  "mode": "READ",
  "args": {
    "order_token": "{{ORDER_ID_1}}"
  },
  "idempotency_key": "idem_001"
}
```

응답:

```json
{
  "status": "SUCCESS",
  "result": {
    "order_status": "SHIPPING",
    "expected_delivery_date": "2026-05-10"
  }
}
```
