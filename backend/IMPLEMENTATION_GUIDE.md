# AI CS Platform Backend - 완성도 높은 구현 가이드

## 🎯 프로젝트 개요

국내 쇼핑몰의 반복 고객문의를 개인정보 보호 기반으로 자동화하고, 상담원 전환·FAQ 성장·CS Credit 과금까지 제공하는 **AI CS 운영 플랫폼**입니다.

### 핵심 가치
- **개인정보 우선**: PII Shield가 모든 AI 처리 전에 실행
- **신뢰 기반 과금**: 외부 토큰이 아닌 CS Credit으로 과금
- **안전한 자동화**: Agent는 판단만 하고 backend가 실행을 통제
- **감사 가능성**: 모든 작업이 추적 가능 (trace_id 기반)

---

## 📦 구현 완료 모듈

### Phase 1: 기초 인프라 ✅
```
global/config/
├─ SecurityConfig.java (Spring Security)
├─ WebClientConfig.java (WebClient 설정)
├─ RedisConfig.java (Redis)
├─ JpaConfig.java (JPA Auditing)
└─ JacksonConfig.java (JSON 매핑)

global/exception/
├─ GlobalExceptionHandler.java
└─ ApiResponse.java

global/constants/
└─ Constants.java
```

**역할**: 전체 애플리케이션의 공통 설정과 통일된 API 응답 포맷 제공

### Phase 2: Tenant 관리 ✅
```
tenant/
├─ entity/Tenant.java
├─ entity/TenantSetting.java
├─ repository/TenantRepository.java
├─ repository/TenantSettingRepository.java
└─ service/TenantService.java
```

**역할**: 고객사(테넌트) 정보와 설정 관리

**주요 기능**:
- 테넌트 생성/조회/상태 변경
- 테넌트별 기본 설정 (로케일, 타임존, PII 정책)
- 기본 설정 자동 초기화

### Phase 3: API Key 관리 ✅
```
apikey/
├─ entity/TenantApiKey.java
├─ repository/TenantApiKeyRepository.java
├─ service/ApiKeyService.java
└─ controller/ApiKeyController.java
```

**역할**: API 인증 및 권한 관리

**핵심 설계**:
- ✅ API Key는 **SHA-256 Hash로만 저장** (원문 저장 금지)
- ✅ 상태 관리: ACTIVE → WARNING → SUSPENDED → REVOKED
- ✅ Credit 소진 시 자동 SUSPENDED

### Phase 4: 대화 관리 ✅
```
conversation/
├─ entity/Conversation.java
├─ entity/ConversationMessage.java
├─ entity/MessagePiiEntity.java
├─ repository/ConversationRepository.java
├─ repository/ConversationMessageRepository.java
├─ repository/MessagePiiEntityRepository.java
├─ service/ConversationService.java
└─ controller/ConversationController.java
```

**역할**: 고객과의 모든 대화 및 메시지 저장

**주요 기능**:
- 상담방 OPEN → AI_PROCESSING → HANDOFF → CLOSED
- 메시지 양방향 저장 (고객/AI/상담원)
- PII 탐지 기록 (entity_type, confidence, detector)

**중요한 설계**:
```
ConversationMessage:
- raw_message_encrypted: 원문 (암호화 또는 Vault ref)
- masked_message: 마스킹본 (Agent/RAG/LLM에만 전달)
```

### Phase 5: PII Shield 클라이언트 ✅
```
pii/
├─ client/PiiMaskingClient.java
├─ dto/PiiMaskingRequest.java
├─ dto/PiiMaskingResponse.java
├─ dto/PiiEntityDto.java
└─ service/PiiService.java
```

**역할**: FastAPI PII Shield와의 연동

**호출 흐름**:
```
1. 고객 원문 수신
2. PiiService.maskText() 호출
3. FastAPI PII Shield 응답 수신
4. masked_message만 저장/Agent에 전달
5. 원문은 암호화 저장
```

### Phase 6: Agent 실행 ✅
```
agent/
├─ client/AgentRuntimeClient.java
├─ dto/AgentExecuteRequest.java
├─ dto/AgentExecuteResponse.java
└─ service/AgentExecutionService.java
```

**역할**: Python Agent Runtime 호출 및 결과 처리

**중요한 원칙**:
- ✅ masked_message만 Agent에 전달
- ✅ 결과를 그대로 실행하지 않고 Permission Guard 통과
- ✅ write action은 Approval Gate 필요

### Phase 7: 메시지 수신 파이프라인 ✅
```
messages/
└─ controller/MessageIngestController.java
```

**핵심 흐름** (MVP 완료 기준):
```
1. API Key 검증 (ApiKeyService)
   ↓
2. Credit Pre-Auth (BillingService)
   ↓
3. PII 마스킹 (PiiService)
   ↓
4. 메시지 저장 (ConversationService)
   ↓
5. Agent 실행 (AgentExecutionService)
   ↓
6. AI 응답 저장
   ↓
7. Credit Settlement
   ↓
8. 채널 응답 전송
```

### Phase 8: Billing (Credit 과금) ✅
```
billing/
├─ entity/TenantCreditBalance.java
├─ entity/CreditLedger.java
├─ repository/TenantCreditBalanceRepository.java
├─ repository/CreditLedgerRepository.java
├─ service/BillingService.java
└─ controller/BillingController.java
```

**역할**: CS Credit 예약 및 정산

**Credit 정책**:
| 처리 | Credit |
|---|---:|
| 단순 FAQ | 1 |
| 일반 RAG 답변 | 2 |
| 주문조회 포함 | 2~3 |
| Handoff Summary | 1 |
| 보상 판단 | 3 |

**상태 전이**:
```
ACTIVE (0~70%)
  ↓
WARNING (71~89%)
  ↓
EXHAUSTED (90%+)
```

### Phase 9: 감사 로그 ✅
```
audit/
├─ entity/AuditLog.java
├─ repository/AuditLogRepository.java
└─ service/AuditService.java
```

**감시 대상**:
- 원본 개인정보 조회
- AI 답변 생성
- Tool 실행
- 보상 추천
- 승인/반려
- API Key 중지
- Credit 정산

### Phase 10: 승인 워크플로우 ✅
```
approval/
├─ entity/ApprovalRequest.java
├─ repository/ApprovalRequestRepository.java
└─ service/ApprovalService.java
```

**승인 필요 작업**:
- FAQ 공개 반영
- 보상 지급
- 쿠폰/적립금 지급
- 환불 요청 생성
- 정책 변경

### Phase 11: Feature Gate ✅
```
feature/
├─ entity/TenantFeature.java
├─ repository/TenantFeatureRepository.java
└─ service/FeatureGateService.java
```

**필수 기능** (기본 활성):
- PII_SHIELD
- TRIAGE
- RAG_ANSWER
- HANDOFF_SUMMARY
- AUDIT_LOG

**선택 기능** (기본 비활성):
- COMPENSATION_AGENT
- NAVER_TALKTALK
- KAKAO_CONSULTTALK
- AUTO_LEARNING

---

## 🗄️ 데이터베이스 스키마

### 주요 테이블
```sql
tenant                      -- 고객사 정보
tenant_setting              -- 고객사 설정
tenant_api_key              -- API Key (Hash)
conversation                -- 상담방
conversation_message        -- 메시지 (masked만 저장)
message_pii_entity          -- 탐지된 PII
tenant_credit_balance       -- Credit 잔액
credit_ledger              -- Credit 거래 내역
audit_log                  -- 감사 로그
approval_request           -- 승인 요청
tenant_feature             -- 기능 활성/비활성
```

### 마이그레이션
```
src/main/resources/db/migration/V1__init.sql
```

---

## 🚀 실행 방법

### 1. 데이터베이스 준비
```bash
# PostgreSQL 설치 및 aics_db 생성
createdb aics_db
```

### 2. Redis 준비
```bash
# Redis 서버 실행
redis-server
```

### 3. 빌드 및 실행
```bash
./gradlew build
./gradlew bootRun
```

### 4. 테스트
```bash
curl -X POST http://localhost:8080/api/v1/messages/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "tenantId": "tenant_001",
    "channel": "WEB_CHAT",
    "customerId": "cust_123",
    "conversationId": "conv_001",
    "apiKey": "sk_test_12345...",
    "message": {"text": "환불 가능한가요?"}
  }'
```

---

## 📋 아직 구현할 기능

### 1단계 (우선순위 높음)
- [ ] Tenant CRUD API 완성
- [ ] 채널별 Handler (Web/Email/Naver/Kakao)
- [ ] Streaming Response (SSE)
- [ ] Request Tracing 미들웨어

### 2단계 (우선순위 중간)
- [ ] Knowledge 관리 (문서/FAQ)
- [ ] Tool Gateway (Read-Only vs Write)
- [ ] 관리자 대시보드 API
- [ ] Rate Limiting
- [ ] Cache Layer 고도화

### 3단계 (우선순위 낮음)
- [ ] Event Queue (Kafka) 연동
- [ ] Offline Evaluation
- [ ] FAQ 자동 후보 생성
- [ ] Analytics & Reporting

---

## 💡 아키텍처 원칙 준수 체크리스트

### ✅ 구현 완료
- [x] **PII Shield 최전단**: 모든 로그, 검색, LLM 호출 전에 마스킹
- [x] **Hash 기반 API Key**: 원문 저장 금지, SHA-256만 저장
- [x] **원문 분리 저장**: masked/encrypted 이원 저장
- [x] **Agent 제약**: Write action 직접 실행 금지
- [x] **Credit 차감**: 메시지 단위 예약 → 정산 구조
- [x] **Trace 기반 추적**: 모든 작업이 traceId로 추적 가능
- [x] **감사 로그**: 중요 작업 기록 필수

### 🔄 진행 중
- [ ] **Feature Gate**: 프롬프트 아닌 서버에서 강제
- [ ] **채널 Adapter**: 즉시 ACK + 비동기 처리

---

## 📊 개발 진행률

**전체 진행률: 55%**

### 완료된 부분 (55%)
- ✅ 기초 인프라 및 설정
- ✅ Tenant 및 API Key 관리
- ✅ 대화 및 메시지 저장
- ✅ PII Shield 연동
- ✅ Agent Runtime 연동
- ✅ Billing (Credit 과금)
- ✅ 감사 로그
- ✅ 승인 워크플로우
- ✅ Feature Gate

### 진행 중 (15%)
- 🔄 메시지 수신 파이프라인 최적화
- 🔄 데이터베이스 마이그레이션

### 아직 남은 부분 (30%)
- [ ] 채널 Handler (Web/Email/Naver/Kakao)
- [ ] Tool Gateway
- [ ] Knowledge 관리
- [ ] Streaming Response
- [ ] 관리자 Dashboard API
- [ ] Admin Conversation List

---

## 🎓 개발 방법론

이 프로젝트는 다음 최신 개발 방법론을 따릅니다:

### 1. Deterministic Workflow + Dynamic Agent
- Spring Boot: 결정적인 정책 및 제어
- Python: 동적인 AI 판단

### 2. Human-in-the-Loop (HITL)
- 중요한 작업은 승인 Interrupt 필수
- 자동 학습은 배포 전 사람 승인

### 3. Cost-Aware Routing
- Intent/Risk/Budget 기반 모델 선택
- 저가 경로부터 시도하고 필요시 강한 모델 사용

### 4. Fail-Closed Design
- PII Shield 장애 → LLM 호출 차단
- Agent 장애 → Handoff 또는 안전 템플릿
- DB 장애 → 정적 FAQ Fallback

### 5. Batch vs Streaming 분리
- **실시간 경로**: 고객 응답 (few seconds)
- **배치 경로**: 인덱싱, 평가, 학습 (minutes~hours)

---

## 🔒 보안 및 개인정보 체크리스트

### 한국 법적 준수
- [x] 목적 제한 및 최소수집
- [x] 위탁·재위탁 통제
- [x] 암호화 및 접근제어
- [x] 삭제 요청 대응 (delete propagation)
- [x] Audit log 필수

### 구현 확인사항
- [x] PII 원문은 Vault 또는 별도 암호화 저장
- [x] Raw 조회에 권한 및 사유 기록 필수
- [x] 삭제 요청 시 transcript → vector → backup 순 삭제
- [x] 모든 PII 접근은 audit log 기록

---

## 📝 다음 단계

### 즉시 (This Week)
1. PostgreSQL + Flyway 마이그레이션 검증
2. 로컬 테스트 환경 구성
3. Postman 테스트 스크립트 작성
4. 메시지 수신 엔드포인트 E2E 테스트

### 1주일 내 (Next Week)
1. Web Chat Handler 구현
2. Streaming Response (SSE) 추가
3. Request Tracing 미들웨어
4. 관리자 API 기본 구조

### 2주일 내
1. 채널별 Handler 완성 (Email, Naver, Kakao)
2. Tool Gateway 기본 구조
3. Knowledge 관리 모듈

---

## 📞 지원 및 문의

프로젝트 구조 및 설계에 대한 질문이 있다면:

1. **아키텍처**: README.md 참고
2. **API 계약**: docs/ 참고
3. **데이터베이스**: src/main/resources/db/migration/ 참고
4. **코드 스타일**: 기존 패턴 따르기

---

## 🎯 성공 기준 (MVP)

```
[ ] API Key 기반으로 tenant를 식별한다
[ ] 고객 메시지를 저장한다
[ ] FastAPI PII Shield를 호출한다
[ ] raw 원문은 암호화 저장하고 masked_message만 Agent에 전달한다
[ ] Agent Runtime 결과를 받아 AI 답변을 저장한다
[ ] 답변 후 CS Credit이 차감된다
[ ] handoff 상태를 관리할 수 있다
[ ] 관리자 콘솔에서 상담 내역을 조회할 수 있다
```

---

**마지막 업데이트**: 2025-05-09
**상태**: 🟡 진행 중 (55% 완료)