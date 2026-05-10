# backend/ — Spring Boot Control Plane 설계

## 1. 역할 정의

`backend/`는 서비스의 중심 서버다.  
Agent를 직접 구현하는 곳이 아니라 **AI 시스템을 안전하게 통제하는 Control Plane**이다.

핵심 책임:

1. 고객사 tenant 관리
2. API Key 발급/검증/중지
3. 상담방과 메시지 저장
4. FastAPI PII Shield 호출
5. Python Agent Runtime 호출
6. 기능 활성/비활성 Feature Gate
7. 권한 통제 Permission Guard
8. CS Credit 과금
9. 승인 workflow
10. 채널 연동
11. Audit Log 저장
12. Tool Gateway 통제

---

## 2. 중요 설계 원칙

### 2.1 Agent가 직접 DB/외부 API를 수정하지 못하게 한다

나쁜 구조:

```text
Agent → 보상 지급 API 직접 호출
Agent → FAQ 공개 반영 직접 수행
Agent → 주문 취소 API 직접 호출
```

좋은 구조:

```text
Agent → Spring Boot Tool Gateway → Policy Guard → Approval Gate → 실행
```

### 2.2 Credit 계산은 실시간 응답 경로에서 무겁게 처리하지 않는다

수신 시에는 다음만 빠르게 확인한다.

- API Key 유효 여부
- tenant 상태
- channel 상태
- feature 활성 여부
- access status

실제 Credit 차감은 `Credit Settlement`와 `Usage Event` 기반으로 정산한다.

### 2.3 PII Shield 실패 시 LLM 호출 금지

FastAPI PII 장애가 발생하면 원문을 Agent Runtime으로 보내면 안 된다.

정책:

```text
PII 정상 → masked_message로 Agent 실행
PII 장애 → LLM 호출 차단 → 상담원 전환 또는 안전 템플릿 응답
```

---

## 3. 추천 패키지 구조

```text
backend/
├─ src/main/java/com/aics/platform/
│  ├─ global/
│  ├─ auth/
│  ├─ tenant/
│  ├─ apikey/
│  ├─ conversation/
│  ├─ pii/
│  ├─ agent/
│  ├─ billing/
│  ├─ feature/
│  ├─ channel/
│  ├─ tool/
│  ├─ knowledge/
│  ├─ approval/
│  ├─ audit/
│  └─ admin/
└─ src/main/resources/
   ├─ application.yml
   └─ db/migration/
```

---

## 4. 모듈별 상세 설계

## 4.1 global/

공통 설정과 예외 처리를 담당한다.

```text
global/
├─ config/
│  ├─ SecurityConfig.java
│  ├─ WebClientConfig.java
│  ├─ RedisConfig.java
│  ├─ JpaConfig.java
│  └─ JacksonConfig.java
├─ exception/
├─ response/
├─ util/
└─ constants/
```

필수 기능:

- 공통 API 응답 포맷
- 전역 예외 처리
- WebClient 설정
- Redis 설정
- 보안 필터
- request tracing

---

## 4.2 tenant/

고객사 정보를 관리한다.

주요 Entity:

```text
Tenant
- id
- name
- business_type
- status: ACTIVE / SUSPENDED / DELETED
- plan
- created_at
- updated_at

TenantSetting
- tenant_id
- default_locale
- timezone
- raw_retention_days
- handoff_enabled
- auto_learning_enabled
```

주요 API:

```http
POST /api/v1/tenants
GET /api/v1/tenants/{tenantId}
PATCH /api/v1/tenants/{tenantId}/status
GET /api/v1/tenants/{tenantId}/settings
PATCH /api/v1/tenants/{tenantId}/settings
```

중요 사항:

- tenant 상태가 `SUSPENDED`이면 Agent Runtime 호출 금지
- plan 변경 시 feature cache 갱신 필요
- tenant별 vector namespace 분리 필수

---

## 4.3 apikey/

고객사 API Key를 관리한다.

Entity:

```text
TenantApiKey
- id
- tenant_id
- api_key_hash
- status: ACTIVE / WARNING / SUSPENDED / REVOKED
- suspended_reason: CREDIT_EXHAUSTED / BILLING_HOLD / MANUAL / ABUSE
- created_at
- suspended_at
- revoked_at
```

API:

```http
POST /api/v1/tenants/{tenantId}/api-keys
GET /api/v1/tenants/{tenantId}/api-keys
PATCH /api/v1/api-keys/{apiKeyId}/suspend
PATCH /api/v1/api-keys/{apiKeyId}/revoke
```

중요 사항:

- API Key 원문은 저장하지 않고 hash만 저장
- Credit 소진 시 API Key와 channel 모두 중지 가능해야 함
- 고객 사이트에 삽입되는 widget key와 server-to-server key를 분리 권장

---

## 4.4 conversation/

상담방과 메시지를 저장한다.

Entity:

```text
Conversation
- id
- tenant_id
- channel
- external_conversation_id
- customer_ref
- status: OPEN / AI_PROCESSING / HANDOFF / CLOSED
- assigned_agent_id
- created_at
- updated_at

ConversationMessage
- id
- conversation_id
- sender_type: CUSTOMER / AI / HUMAN_AGENT / ADMIN
- raw_message_vault_ref
- raw_message_encrypted
- masked_message
- has_pii
- pii_detected_count
- ai_generated
- created_at

MessagePiiEntity
- id
- message_id
- entity_type
- token
- vault_ref
- original_value_encrypted
- confidence
- detector
- start_index
- end_index
```

API:

```http
POST /api/v1/messages/ingest
GET /api/v1/conversations
GET /api/v1/conversations/{conversationId}
GET /api/v1/conversations/{conversationId}/messages
POST /api/v1/conversations/{conversationId}/handoff
POST /api/v1/conversations/{conversationId}/close
```

메시지 수신 흐름:

```text
1. API Key 검증
2. tenant 상태 확인
3. Credit Pre-Auth
4. PII Shield 호출
5. raw 암호화 저장
6. masked_message 저장
7. Agent Runtime 호출
8. AI 응답 저장
9. Credit Settlement
10. 채널 응답 전송
```

중요 사항:

- `masked_message`만 Agent Runtime에 전달
- `raw_message` 조회는 권한과 사유 기록 필요
- handoff 상태에서는 AI 자동응답 제한

---

## 4.5 pii/

FastAPI PII Shield와 연동한다.

구성:

```text
pii/
├─ client/PiiMaskingClient.java
├─ dto/PiiMaskingRequest.java
├─ dto/PiiMaskingResponse.java
├─ dto/PiiEntityDto.java
├─ service/PiiPolicyService.java
├─ service/PiiVaultService.java
├─ entity/TenantPiiPolicy.java
├─ entity/TenantPiiPattern.java
└─ repository/
```

TenantPiiPolicy:

```text
- tenant_id
- mask_name
- mask_phone
- mask_email
- mask_address
- mask_order_id
- raw_retention_days
- show_raw_to_agent
```

TenantPiiPattern:

```text
- tenant_id
- pattern_name
- entity_type
- regex_pattern
- enabled
```

중요 사항:

- 핵심 개인정보 마스킹은 OFF 불가
- 고객사별 주문번호 패턴은 Pro 이상 기능으로 제공 가능
- FastAPI 요청/응답에서 원본 값은 즉시 암호화 저장

---

## 4.6 agent/

Python Agent Runtime을 호출한다.

구성:

```text
agent/
├─ client/AgentRuntimeClient.java
├─ dto/AgentExecuteRequest.java
├─ dto/AgentExecuteResponse.java
├─ dto/AgentTraceDto.java
├─ dto/AgentRouteDto.java
└─ service/AgentExecutionService.java
```

AgentExecuteRequest 예시:

```json
{
  "trace_id": "trc_001",
  "tenant_id": "mall_001",
  "conversation_id": "conv_001",
  "masked_message": "주문번호 {{ORDER_ID_1}} 환불 가능한가요?",
  "feature_flags": {
    "rag_answer": true,
    "handoff_summary": true,
    "compensation_agent": false
  }
}
```

중요 사항:

- Agent Runtime 결과를 그대로 실행하지 말고 Permission Guard를 통과시킨다
- 보상/환불/FAQ 공개/주소변경 같은 write action은 승인 필요
- Agent 결과는 `agent_trace`로 저장

---

## 4.7 billing/

CS Credit 과금을 처리한다.

Entity:

```text
TenantCreditBalance
- tenant_id
- plan_id
- included_credits
- purchased_credits
- used_credits
- remaining_credits
- billing_period_start
- billing_period_end
- status: ACTIVE / WARNING / EXHAUSTED

CreditLedger
- id
- tenant_id
- conversation_id
- message_id
- event_type
- reserved_credit
- settled_credit
- status: RESERVED / SETTLED / REFUNDED / FAILED
- created_at

UsageEvent
- id
- tenant_id
- usage_type
- credits_used
- trace_id
- created_at
```

Credit 정책:

| 처리 | Credit |
|---|---:|
| 단순 FAQ | 1 |
| 일반 RAG 답변 | 2 |
| 주문조회 포함 | 2~3 |
| Handoff Summary | 1 |
| 보상 판단 | 3 |
| FAQ 후보 생성 | Batch Credit |

중요 사항:

- 외부 LLM 토큰을 고객에게 노출하지 않음
- 고객사에게는 CS Credit만 표시
- 80/90/100% 사용량 알림
- Credit 소진 시 신규 AI intake 차단
- 기존 상담은 안전하게 handoff로 마무리

---

## 4.8 feature/

고객사별 기능 활성 여부와 권한을 통제한다.

필수 기능:

- PII Shield
- Basic Triage
- RAG Answer
- Handoff Summary
- Audit Log
- Billing Ledger

선택 기능:

- 보상 판단
- 악용 감지
- Knowledge Growth
- 자동 학습 후보
- 네이버/카카오 연동
- 고급 리포트

고객사 비노출:

- 코드 자동 개선
- PR 생성
- 내부 에러 감시
- 모델 원가 분석

중요 사항:

- Feature Gate는 프롬프트가 아니라 서버에서 강제
- Agent가 비활성 기능을 요청해도 backend가 차단

---

## 4.9 channel/

채널별 메시지 수신과 응답을 담당한다.

지원 순서:

1. Web Chat
2. Email
3. Naver TalkTalk
4. Kakao 상담톡
5. Instagram DM

구성:

```text
channel/
├─ controller/WebChatWebhookController.java
├─ controller/KakaoWebhookController.java
├─ controller/NaverTalkWebhookController.java
├─ service/ChannelDispatchService.java
├─ service/WebChatService.java
├─ service/KakaoTalkService.java
├─ service/NaverTalkService.java
└─ entity/TenantChannel.java
```

중요 사항:

- 외부 webhook은 즉시 ACK 후 내부 queue 처리 권장
- 채널 장애 시 retry queue 필요
- Credit 소진 시 channel status도 SUSPENDED 가능해야 함

---

## 4.10 tool/

Agent의 외부 업무 실행을 통제한다.

Tool 종류:

| Tool | 권한 | 설명 |
|---|---|---|
| Order Lookup | READ | 주문 상태 조회 |
| Delivery Lookup | READ | 배송/송장 조회 |
| Refund Eligibility | READ | 환불 가능 여부 확인 |
| Exchange Eligibility | READ | 교환 가능 여부 확인 |
| Coupon/Point 지급 | WRITE | 승인 필요 |
| Refund Request | WRITE | 승인 필요 |
| Address Change | WRITE | 본인확인/승인 필요 |

중요 사항:

- READ Tool은 자동 허용 가능
- WRITE Tool은 Policy Gate + Approval Gate 필수
- 모든 Tool 실행은 idempotency key 필요
- 결과는 ToolExecution으로 저장

---

## 4.11 knowledge/

FAQ/정책 문서를 관리한다.

Entity:

```text
KnowledgeDocument
- id
- tenant_id
- title
- doc_type
- visibility
- version
- status: DRAFT / APPROVED / ARCHIVED
- source_hash
- approved_by
- created_at
- updated_at

KnowledgeChunk
- id
- tenant_id
- document_id
- chunk_text_masked
- embedding_id
- metadata_json
- policy_version
- deleted_at
```

중요 사항:

- 문서 승인 전에는 RAG에 반영하지 않음
- tenant별 vector namespace 분리
- 상담이력 원문을 직접 embedding하지 않음
- 마스킹/가명처리 후 FAQ 후보화

---

## 4.12 approval/

관리자 승인이 필요한 작업을 처리한다.

승인 대상:

- FAQ 공개 반영
- 보상 지급
- 쿠폰/적립금 지급
- 환불 요청 생성
- 정책 변경
- 자동 학습 결과 반영

Entity:

```text
ApprovalRequest
- id
- tenant_id
- request_type
- requested_by_agent
- proposed_action
- reason
- risk_level
- status: PENDING / APPROVED / REJECTED
- approved_by
- created_at
- resolved_at
```

---

## 4.13 audit/

감사 로그를 저장한다.

Audit 대상:

- 원본 개인정보 조회
- AI 답변 생성
- Agent Route
- Tool 실행
- 보상 추천
- 승인/반려
- API Key 중지
- Credit 정산

중요 사항:

- 법적 분쟁/개인정보 이슈 대응을 위해 필수
- 고객사 관리자와 내부 운영자 조회 권한 분리

---

## 5. backend 개발 우선순위

1. Tenant / API Key
2. Conversation / Message
3. PII Client 연동
4. Agent Runtime Client 연동
5. Billing Credit PreAuth / Settlement
6. Handoff Queue
7. Knowledge Document
8. Admin API
9. Channel Adapter
10. Tool Gateway
11. Approval Workflow
12. Audit Dashboard

---

## 6. backend 완료 기준

MVP 완료 기준:

```text
1. API Key 기반으로 tenant를 식별한다.
2. 고객 메시지를 저장한다.
3. FastAPI PII Shield를 호출한다.
4. raw 원문은 암호화 저장하고 masked_message만 Agent에 전달한다.
5. Agent Runtime 결과를 받아 AI 답변을 저장한다.
6. 답변 후 CS Credit이 차감된다.
7. handoff 상태를 관리할 수 있다.
8. 관리자 콘솔에서 상담 내역을 조회할 수 있다.
```
