# agent-runtime/ — Python Agent Runtime 설계

## 1. 역할 정의

`agent-runtime/`은 AI 판단과 RAG 답변을 수행하는 Python 서버다.
Spring Boot가 권한/저장/과금/승인을 담당하고, Agent Runtime은 판단과 생성만 담당한다.

핵심 책임:

1. Inquiry Triage
2. RAG Answer
3. Evidence Validation
4. Handoff 판단
5. Handoff Summary 생성
6. 보상/환불 정책 판단
7. Tool Plan 생성
8. Knowledge Gap 이벤트 생성
9. FAQ 후보/자동학습 배치 처리

---

## 2. 중요 설계 원칙

### 2.1 Agent Runtime은 원문 개인정보를 받지 않는다

입력은 반드시 `masked_message`다.

금지:

```text
raw_message → Agent Runtime
```

허용:

```text
masked_message → Agent Runtime
```

### 2.2 Agent는 직접 write action을 실행하지 않는다

금지:

```text
Agent → 쿠폰 지급
Agent → 환불 생성
Agent → FAQ 공개 반영
```

허용:

```text
Agent → Tool Plan 생성
Spring Boot → Policy Guard / Approval Gate → 실행
```

### 2.3 실시간 경로와 배치 경로를 분리한다

실시간 Agent:

- Inquiry Triage Agent
- RAG Answer Agent
- Evidence Validation Agent
- Handoff Agent
- Handoff Summary Agent
- Compensation Policy Agent 조건부

배치 Agent:

- Knowledge Gap Agent
- FAQ Candidate Agent
- Admin Answer Structuring Agent
- Duplicate Knowledge Agent
- Offline QA Evaluation Agent
- Conversation Learning Agent

---

## 3. 폴더 구조

```text
agent-runtime/
├─ app/
│  ├─ main.py                    # FastAPI 앱 진입점
│  ├─ core/
│  │  ├─ config.py              # 설정 관리
│  │  └─ logging.py             # 로깅 설정
│  ├─ api/
│  │  ├─ routes.py              # API 라우터
│  │  └─ v1/
│  │     ├─ health.py           # 헬스체크 엔드포인트
│  │     └─ agents.py           # Agent 실행 엔드포인트
│  ├─ schemas/
│  │  └─ agent.py               # Pydantic 스키마
│  ├─ agents/
│  │  ├─ triage_agent.py        # Inquiry Triage Agent
│  │  └─ rag_agent.py           # RAG Answer Agent
│  ├─ workflows/                 # LangGraph 워크플로우 (미구현)
│  ├─ rag/
│  │  └─ vector_store.py        # 벡터 저장소
│  ├─ llm/
│  │  └─ openai_client.py       # OpenAI 클라이언트
│  ├─ prompts/                   # 프롬프트 템플릿 (미구현)
│  ├─ tools/
│  │  └─ order_tool.py          # 주문 조회 도구
│  ├─ knowledge/                 # 지식 관리 (미구현)
│  ├─ batch/
│  │  └─ knowledge_gap_agent.py # 배치 Agent
│  ├─ evaluation/                # 평가 도구 (미구현)
│  └─ tests/
│     └─ test_agents.py         # Agent 테스트
├─ pyproject.toml                # 프로젝트 설정
├─ uv.lock                       # 의존성 잠금
├─ Dockerfile                    # 컨테이너화
└─ README.md                     # 이 파일
```

---

## 4. 설치 및 실행

### 4.1 환경 설정

```bash
# 의존성 설치
uv sync

# 환경 변수 설정 (.env 파일 생성)
OPENAI_API_KEY=your-key-here
```

### 4.2 Qdrant Vector DB

로컬 Qdrant 실행:

```bash
docker compose -f docker-compose.qdrant.yml up -d
```

Agent Runtime에서 Qdrant 사용:

```bash
VECTOR_DB_TYPE=qdrant
QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION=aics_knowledge_chunks
EMBEDDING_DIMENSION=1536
```

### 4.3 실행

```bash
# 개발 모드
uv run uvicorn app.main:app --reload

# 프로덕션 모드
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 4.3 Docker 빌드

```bash
docker build -t agent-runtime .
docker run -p 8000:8000 agent-runtime
```

---

## 5. API 사용법

### 5.1 헬스체크

```http
GET /health
```

### 5.2 Agent 실행

```http
POST /api/v1/agents/execute
Content-Type: application/json

{
  "trace_id": "trc_001",
  "tenant_id": "mall_001",
  "conversation_id": "conv_001",
  "masked_message": "주문번호 {{ORDER_ID_1}} 환불 가능한가요?",
  "feature_flags": {
    "rag_answer": true,
    "order_read_tool": true
  }
}
```

### 5.3 Knowledge 문서 인덱싱

승인된 FAQ/정책 문서를 configured vector store(FAISS/Qdrant)에 chunk 단위로 인덱싱한다.

```http
POST /api/v1/knowledge/documents/index
Content-Type: application/json

{
  "traceId": "trc_index_001",
  "tenantId": "mall_001",
  "documents": [
    {
      "docId": "refund_policy_v12",
      "title": "Refund Policy",
      "docType": "REFUND_POLICY",
      "policyVersion": "v12",
      "visibility": "customer_public",
      "approved": true,
      "approvedBy": "admin_01",
      "updatedAt": "2026-05-20",
      "content": "Refunds are available within 7 days after product receipt."
    }
  ],
  "chunking": {
    "maxChars": 1200,
    "overlapChars": 160
  },
  "replaceExisting": true
}
```

샘플 MegaCommerce FAQ/정책 seed:

```bash
uv run python scripts/seed_knowledge.py --file samples/megacommerce_korea_faq.json
```

RAG smoke query:

```bash
uv run python scripts/smoke_rag.py --query "환불은 상품 수령 후 며칠 이내 가능한가요?" --intent REFUND_REQUEST
```

`OPENAI_API_KEY`가 없으면 근거 검색은 확인되지만 답변 생성은 안전 fallback으로 처리된다.

응답:

```json
{
  "traceId": "trc_index_001",
  "tenantId": "mall_001",
  "indexedDocuments": 1,
  "indexedChunks": 1,
  "skippedDocuments": 0,
  "results": [
    {
      "docId": "refund_policy_v12",
      "indexedChunks": 1,
      "skipped": false,
      "reason": null
    }
  ],
  "status": "success"
}
```

응답:

```json
{
  "trace_id": "trc_001",
  "result": {
    "intent": "REFUND_REQUEST",
    "confidence": 0.85,
    "rag_answer": {
      "answer": "환불은 상품 수령 후 7일 이내 가능합니다.",
      "confidence": 0.9,
      "sources": [...]
    }
  },
  "status": "success"
}
```

---

## 6. 테스트

```bash
# 모든 테스트 실행
uv run pytest

# 특정 테스트
uv run pytest app/tests/test_agents.py::TestTriageAgent::test_execute_basic -v
```

---

## 7. 개발 방법론 적용

이 프로젝트는 Scrum 방법론을 기반으로 개발되었습니다:

- **2주 스프린트**: MVP 기능 우선 개발
- **TDD**: 테스트 먼저 작성 후 구현
- **Code Review**: 모든 PR 검토
- **CI/CD**: 자동화된 빌드 및 테스트
- **Pair Programming**: 복잡한 Agent 로직 개발 시 적용

---

## 8. 확장 계획

- LangGraph 기반 워크플로우 구현
- 추가 Agent (Handoff, Compensation) 개발
- 배치 처리 파이프라인 구축
- 모니터링 및 로깅 강화
- 성능 최적화 및 캐싱
└─ README.md
```

---

## 4. API 설계

## 4.1 GET /health

상태 확인.

## 4.2 POST /agent/execute

실시간 고객 메시지를 처리한다.

요청:

```json
{
  "trace_id": "trc_001",
  "tenant_id": "mall_001",
  "conversation_id": "conv_001",
  "masked_message": "주문번호 {{ORDER_ID_1}} 환불 가능한가요?",
  "conversation_summary": "이전 문의 없음",
  "feature_flags": {
    "rag_answer": true,
    "order_read_tool": true,
    "refund_workflow": true,
    "compensation_agent": false
  },
  "tenant_policy_summary": {
    "compensation_enabled": true,
    "max_auto_point": 0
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
  "reply": "환불 가능 여부는 상품 수령일과 사용 여부에 따라 달라집니다. 주문 정보를 확인한 뒤 안내드릴게요.",
  "agent_route": [
    "INQUIRY_TRIAGE_AGENT",
    "RAG_ANSWER_AGENT",
    "EVIDENCE_VALIDATION_AGENT"
  ],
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
    "model_tier": "balanced",
    "input_tokens": 4200,
    "output_tokens": 640,
    "estimated_credits": 2.4,
    "latency_ms": 3100
  }
}
```

---

## 5. agents/ 설계

## 5.1 Main Agent

전체 실행 흐름을 관리한다.

역할:

1. 입력 검증
2. Inquiry Triage Agent 호출
3. agent_route 결정
4. 필요한 Agent만 실행
5. 최종 답변/도구 계획/handoff 여부 반환

중요:

- 모든 Agent를 매번 실행하지 않는다.
- 비활성 feature는 실행하지 않는다.
- high risk는 AI 답변 제한 가능.

---

## 5.2 Inquiry Triage Agent

Intent, Emotion, Risk, Priority, Route를 한 번에 판단한다.

출력 예시:

```json
{
  "intent": "DELIVERY_DELAY",
  "sub_intent": "COMPENSATION_EXPECTED",
  "confidence": 0.91,
  "emotion": {
    "level": "HIGH",
    "anger_score": 0.82,
    "urgency_score": 0.76
  },
  "risk": {
    "level": "MEDIUM",
    "types": ["FINANCIAL", "COMPLAINT"]
  },
  "priority": "HIGH",
  "decision": {
    "answer_allowed": true,
    "handoff_required": false,
    "compensation_check_required": true,
    "rag_required": true,
    "grounding_check_required": true
  },
  "agent_route": [
    "RAG_ANSWER_AGENT",
    "EVIDENCE_VALIDATION_AGENT",
    "COMPENSATION_POLICY_AGENT"
  ]
}
```

Intent 목록:

| Intent | 설명 |
|---|---|
| DELIVERY_STATUS | 배송 상태 문의 |
| DELIVERY_DELAY | 배송 지연 |
| ORDER_CANCEL | 주문 취소 |
| REFUND_REQUEST | 환불 요청 |
| EXCHANGE_REQUEST | 교환 요청 |
| PRODUCT_QUESTION | 상품 문의 |
| PAYMENT_ISSUE | 결제 문제 |
| COUPON_POINT | 쿠폰/적립금 문의 |
| COMPLAINT | 일반 불만 |
| STRONG_COMPLAINT | 강성 불만 |
| LEGAL_RISK | 법적 위험 |
| PRIVACY_ISSUE | 개인정보 이슈 |
| HUMAN_REQUEST | 상담원 요청 |
| UNKNOWN | 분류 불가 |

---

## 5.3 RAG Answer Agent

문서 기반 답변을 생성한다.

처리 흐름:

```text
Query Rewrite
↓
Retriever
↓
Context Builder
↓
Answer Generation
↓
Citation 생성
```

MVP:

```text
Vector Search top_k=3~5
```

고도화:

```text
Hybrid Search + Rerank + Evidence Selection
```

중요:

- 근거 문서가 없으면 답변하지 않는다.
- 정책 충돌 시 handoff 또는 관리자 확인으로 넘긴다.
- 답변에는 고객에게 공개 가능한 정보만 사용한다.

---

## 5.4 Evidence Validation Agent

답변이 문서 근거와 일치하는지 검증한다.

검증 항목:

- 답변이 검색된 문서 안의 내용인지
- 보상/환불 조건을 과장하지 않았는지
- 금지 표현을 쓰지 않았는지
- 정책 버전이 최신인지
- 근거 문서끼리 충돌하지 않는지

결과:

```json
{
  "grounding_score": 0.91,
  "answer_allowed": true,
  "issues": []
}
```

---

## 5.5 Handoff Agent

상담원 전환 여부를 판단한다.

handoff 조건:

- 고객이 사람 연결 요청
- 법적 신고/소비자원/언론 제보 언급
- 개인정보 유출 의심
- 답변 근거 부족
- 반복 불만
- 보상/환불 분쟁
- 강한 감정 점수

---

## 5.6 Handoff Summary Agent

상담원에게 넘길 요약을 만든다.

출력 예시:

```json
{
  "summary": "고객은 배송 지연으로 불만을 제기했습니다.",
  "intent": "DELIVERY_DELAY",
  "risk_level": "MEDIUM",
  "emotion_level": "HIGH",
  "previous_actions": [
    "배송 정책 안내",
    "주문번호 요청"
  ],
  "recommended_action": "주문 상태 확인 후 예상 도착일 안내"
}
```

중요:

- handoff summary는 필수 기능이다.
- masked_message 기반으로 생성한다.
- 상담원이 고객에게 같은 설명을 반복 요청하지 않도록 해야 한다.

---

## 5.7 Compensation Policy Agent

보상 가능성을 추천한다.

중요:

- 실제 보상 지급은 하지 않는다.
- 보상 금액은 정책 엔진/승인 시스템이 결정한다.
- Agent는 추천과 이유만 제공한다.

출력 예시:

```json
{
  "compensation_recommended": true,
  "recommended_type": "POINT",
  "recommended_amount": 3000,
  "approval_required": true,
  "reason": "배송 지연 5일 이상으로 고객사 정책상 보상 후보"
}
```

---

## 6. rag/ 설계

```text
rag/
├─ query_rewrite.py
├─ retriever.py
├─ hybrid_search.py
├─ reranker.py
├─ context_builder.py
├─ grounding_checker.py
└─ citation_builder.py
```

문서 metadata:

```json
{
  "tenant_id": "mall_001",
  "doc_id": "refund_policy_v12",
  "doc_type": "REFUND_POLICY",
  "policy_version": "v12",
  "visibility": "customer_public",
  "approved_by": "admin_01",
  "updated_at": "2026-05-09",
  "source_hash": "..."
}
```

중요:

- tenant별 namespace 분리
- 상담 이력 원문 embedding 금지
- 승인된 문서만 인덱싱
- policy_version 관리 필수

---

## 7. llm/ 설계

```text
llm/
├─ base.py
├─ router.py
├─ openai_provider.py
├─ gemini_provider.py
├─ groq_provider.py
├─ claude_provider.py
├─ prompt_registry.py
└─ token_meter.py
```

원칙:

- 고객사에게 모델명 노출하지 않음
- 내부 model tier만 사용

Model tier 예시:

| tier | 용도 |
|---|---|
| fast_low_cost | 단순 FAQ, triage |
| balanced | 일반 RAG 답변 |
| premium_reasoning | 보상/정책/고위험 판단 |
| batch_low_cost | 자동 학습/평가 배치 |

---

## 8. tools/ 설계

Agent Runtime은 Tool Plan만 생성한다.
실행은 Spring Boot Tool Gateway가 담당한다.

Tool Plan 예시:

```json
{
  "tool": "order_status_lookup",
  "mode": "READ",
  "args": {
    "order_token": "{{ORDER_ID_1}}"
  },
  "approval_required": false
}
```

WRITE action은 직접 실행 금지.

---

## 9. batch/ 설계

배치 Agent는 실시간 답변 경로에서 제외한다.

```text
batch/
├─ knowledge_gap_job.py
├─ faq_candidate_job.py
├─ admin_answer_structuring_job.py
├─ duplicate_knowledge_job.py
├─ offline_evaluation_job.py
└─ conversation_learning_job.py
```

자동 반영 금지:

```text
후보 생성 → 관리자 승인 → RAG 반영
```

---

## 10. 완료 기준

MVP 완료 기준:

```text
1. /agent/execute API가 동작한다.
2. Inquiry Triage Agent가 intent/risk/route를 반환한다.
3. RAG Answer Agent가 문서 기반 답변을 생성한다.
4. Evidence 정보가 반환된다.
5. handoff_required가 true일 때 Handoff Summary가 생성된다.
6. Agent Runtime은 write action을 직접 실행하지 않는다.
7. token/latency/route가 trace로 반환된다.
```
