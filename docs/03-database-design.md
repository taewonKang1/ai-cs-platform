# 03. 데이터베이스 설계

## 1. 핵심 테이블 목록

| 테이블 | 목적 |
|---|---|
| tenant | 고객사 |
| tenant_api_key | API Key |
| tenant_feature | 기능 설정 |
| tenant_pii_policy | PII 정책 |
| tenant_pii_pattern | 고객사별 PII 패턴 |
| conversation | 상담방 |
| conversation_message | 메시지 |
| message_pii_entity | 탐지된 개인정보 |
| tenant_credit_balance | Credit 잔액 |
| credit_ledger | Credit 사용 내역 |
| agent_trace | Agent 실행 추적 |
| tool_execution | Tool 실행 내역 |
| knowledge_document | 문서 |
| knowledge_chunk | 문서 chunk |
| approval_request | 승인 요청 |
| audit_log | 감사 로그 |

---

## 2. tenant

```sql
CREATE TABLE tenant (
  id UUID PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  business_type VARCHAR(100),
  plan VARCHAR(50) NOT NULL,
  status VARCHAR(30) NOT NULL,
  created_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL
);
```

---

## 3. tenant_api_key

```sql
CREATE TABLE tenant_api_key (
  id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL,
  api_key_hash VARCHAR(255) NOT NULL,
  status VARCHAR(30) NOT NULL,
  suspended_reason VARCHAR(100),
  created_at TIMESTAMP NOT NULL,
  suspended_at TIMESTAMP,
  revoked_at TIMESTAMP
);
```

중요:

- API Key 원문 저장 금지
- hash만 저장

---

## 4. conversation

```sql
CREATE TABLE conversation (
  id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL,
  channel VARCHAR(50) NOT NULL,
  external_conversation_id VARCHAR(255),
  customer_ref VARCHAR(255),
  status VARCHAR(50) NOT NULL,
  assigned_agent_id UUID,
  created_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL
);
```

---

## 5. conversation_message

```sql
CREATE TABLE conversation_message (
  id UUID PRIMARY KEY,
  conversation_id UUID NOT NULL,
  sender_type VARCHAR(50) NOT NULL,
  raw_message_vault_ref VARCHAR(255),
  raw_message_encrypted TEXT,
  masked_message TEXT NOT NULL,
  has_pii BOOLEAN NOT NULL DEFAULT FALSE,
  pii_detected_count INT NOT NULL DEFAULT 0,
  ai_generated BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMP NOT NULL
);
```

중요:

- Agent/RAG/LLM에는 masked_message만 전달
- raw 원문 조회는 audit log 필요

---

## 6. message_pii_entity

```sql
CREATE TABLE message_pii_entity (
  id UUID PRIMARY KEY,
  message_id UUID NOT NULL,
  entity_type VARCHAR(50) NOT NULL,
  token VARCHAR(100) NOT NULL,
  vault_ref VARCHAR(255),
  original_value_encrypted TEXT,
  confidence DECIMAL(5,4),
  detector VARCHAR(50),
  start_index INT,
  end_index INT,
  created_at TIMESTAMP NOT NULL
);
```

---

## 7. tenant_credit_balance

```sql
CREATE TABLE tenant_credit_balance (
  tenant_id UUID PRIMARY KEY,
  plan_id VARCHAR(50),
  included_credits DECIMAL(12,2) NOT NULL DEFAULT 0,
  purchased_credits DECIMAL(12,2) NOT NULL DEFAULT 0,
  used_credits DECIMAL(12,2) NOT NULL DEFAULT 0,
  remaining_credits DECIMAL(12,2) NOT NULL DEFAULT 0,
  billing_period_start DATE NOT NULL,
  billing_period_end DATE NOT NULL,
  status VARCHAR(30) NOT NULL,
  updated_at TIMESTAMP NOT NULL
);
```

---

## 8. credit_ledger

```sql
CREATE TABLE credit_ledger (
  id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL,
  conversation_id UUID,
  message_id UUID,
  event_type VARCHAR(100) NOT NULL,
  reserved_credit DECIMAL(10,2),
  settled_credit DECIMAL(10,2),
  status VARCHAR(30) NOT NULL,
  created_at TIMESTAMP NOT NULL
);
```

---

## 9. agent_trace

```sql
CREATE TABLE agent_trace (
  id UUID PRIMARY KEY,
  trace_id VARCHAR(100) NOT NULL,
  tenant_id UUID NOT NULL,
  conversation_id UUID,
  route TEXT,
  model_tier VARCHAR(50),
  prompt_version VARCHAR(100),
  input_token_count INT,
  output_token_count INT,
  retrieval_count INT,
  tool_call_count INT,
  latency_ms INT,
  cost_estimate DECIMAL(12,6),
  created_at TIMESTAMP NOT NULL
);
```

고객에게 `cost_estimate`는 노출하지 않는다.

---

## 10. tool_execution

```sql
CREATE TABLE tool_execution (
  id UUID PRIMARY KEY,
  trace_id VARCHAR(100) NOT NULL,
  tenant_id UUID NOT NULL,
  tool_name VARCHAR(100) NOT NULL,
  mode VARCHAR(20) NOT NULL,
  approval_required BOOLEAN NOT NULL,
  approval_status VARCHAR(30),
  idempotency_key VARCHAR(255),
  status VARCHAR(30) NOT NULL,
  result_summary TEXT,
  created_at TIMESTAMP NOT NULL
);
```

---

## 11. knowledge_document

```sql
CREATE TABLE knowledge_document (
  id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL,
  title VARCHAR(255) NOT NULL,
  doc_type VARCHAR(100) NOT NULL,
  visibility VARCHAR(50) NOT NULL,
  version VARCHAR(100),
  status VARCHAR(30) NOT NULL,
  source_hash VARCHAR(255),
  approved_by UUID,
  created_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL
);
```

---

## 12. knowledge_chunk

```sql
CREATE TABLE knowledge_chunk (
  id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL,
  document_id UUID NOT NULL,
  chunk_text_masked TEXT NOT NULL,
  embedding_id VARCHAR(255),
  metadata_json JSONB,
  policy_version VARCHAR(100),
  deleted_at TIMESTAMP
);
```

---

## 13. approval_request

```sql
CREATE TABLE approval_request (
  id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL,
  request_type VARCHAR(100) NOT NULL,
  requested_by_agent VARCHAR(100),
  proposed_action JSONB NOT NULL,
  reason TEXT,
  risk_level VARCHAR(30),
  status VARCHAR(30) NOT NULL,
  approved_by UUID,
  created_at TIMESTAMP NOT NULL,
  resolved_at TIMESTAMP
);
```

---

## 14. audit_log

```sql
CREATE TABLE audit_log (
  id UUID PRIMARY KEY,
  tenant_id UUID,
  actor_type VARCHAR(50) NOT NULL,
  actor_id VARCHAR(100),
  action VARCHAR(100) NOT NULL,
  resource_type VARCHAR(100),
  resource_id VARCHAR(100),
  reason TEXT,
  metadata JSONB,
  created_at TIMESTAMP NOT NULL
);
```

Audit 대상:

- 원본 개인정보 조회
- AI 답변 생성
- Tool 실행
- 승인/반려
- API Key 중지
- Credit 정산
- FAQ 반영
