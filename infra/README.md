# infra/ — 인프라 및 배포 설계

## 1. 역할 정의

`infra/`는 로컬 개발, 테스트, 배포, 모니터링, DB, Redis, Vector DB 설정을 관리한다.

대상 서비스:

- Spring Boot backend
- FastAPI pii-service
- Python agent-runtime
- PostgreSQL
- Redis
- Vector DB
- frontend-admin
- frontend-widget
- monitoring stack

---

## 2. 로컬 개발 구성

```text
backend          : Spring Boot
pii-service      : FastAPI
agent-runtime    : FastAPI
postgres         : RDB
redis            : cache / rate limit / queue
vector-db        : Chroma 또는 Qdrant
frontend-admin   : Vite React
frontend-widget  : Vite React library
```

초기 `docker-compose.local.yml`에 포함할 서비스:

```yaml
services:
  postgres:
  redis:
  chroma:
  backend:
  pii-service:
  agent-runtime:
  frontend-admin:
```

---

## 3. 폴더 구조

```text
infra/
├─ docker/
├─ compose/
├─ nginx/
├─ postgres/
├─ redis/
├─ vector-db/
├─ monitoring/
└─ k8s/
```

---

## 4. 네트워크 구조

```text
public internet
    ↓
Nginx / API Gateway
    ↓
backend
    ↓
internal network
    ├─ pii-service
    ├─ agent-runtime
    ├─ postgres
    ├─ redis
    └─ vector-db
```

중요:

- pii-service와 agent-runtime은 외부 직접 노출 금지
- 외부 요청은 backend를 통해서만 처리
- 내부 서비스 간 통신에는 service token 또는 mTLS 고려

---

## 5. 환경변수 설계

공통 `.env.example`:

```env
# Backend
BACKEND_PORT=8080
DATABASE_URL=jdbc:postgresql://postgres:5432/aics
DATABASE_USERNAME=aics
DATABASE_PASSWORD=aics_password
REDIS_HOST=redis
REDIS_PORT=6379
PII_SERVICE_URL=http://pii-service:8001
AGENT_RUNTIME_URL=http://agent-runtime:8002

# PII
PII_SERVICE_PORT=8001
PII_INTERNAL_API_KEY=change-me

# Agent Runtime
AGENT_RUNTIME_PORT=8002
OPENAI_API_KEY=
GEMINI_API_KEY=
GROQ_API_KEY=
CLAUDE_API_KEY=
VECTOR_DB_URL=http://chroma:8000

# Frontend
VITE_BACKEND_API_URL=http://localhost:8080
```

주의:

- 실제 API Key는 Git에 커밋 금지
- `.env.example`만 커밋
- 운영환경 secret은 Secret Manager 사용 권장

---

## 6. DB 설계 인프라

PostgreSQL 사용.

주요 용도:

- tenant
- conversation
- message
- billing ledger
- feature config
- audit log
- approval request
- knowledge metadata

Vector DB에는 원문 개인정보가 들어가면 안 된다.

Vector DB 저장 대상:

- 승인된 FAQ
- 마스킹/가명처리된 문서 chunk
- 고객 공개 가능 지식

---

## 7. Redis 사용처

| 용도 | 설명 |
|---|---|
| API rate limit | tenant별 요청 제한 |
| access status cache | tenant/API Key 상태 캐시 |
| feature flag cache | 고객사 기능 설정 캐시 |
| usage event queue | Credit 정산 이벤트 |
| channel event queue | webhook 비동기 처리 |
| short-lived lock | 중복 처리 방지 |

---

## 8. Vector DB 선택

MVP 추천:

- Chroma: 빠른 실험용
- Qdrant: 서비스화에 더 적합

운영 고도화:

- tenant별 collection/namespace 분리
- metadata filtering 필수
- policy_version 기준 검색
- 승인 문서만 인덱싱

---

## 9. 모니터링 설계

수집 지표:

| 지표 | 설명 |
|---|---|
| backend latency | API 응답 시간 |
| pii latency | PII 마스킹 시간 |
| agent latency | Agent 처리 시간 |
| llm latency | 모델 응답 시간 |
| vector search latency | RAG 검색 시간 |
| error rate | 서비스별 오류율 |
| credit usage | 고객사별 Credit 사용량 |
| handoff rate | 상담원 전환율 |
| grounding failure rate | 근거 검증 실패율 |

도구:

- Prometheus
- Grafana
- Loki
- OpenTelemetry

---

## 10. 장애 대응 원칙

| 장애 | 대응 |
|---|---|
| PII 장애 | AI 호출 중단, 상담원 전환 |
| Agent Runtime 장애 | 템플릿 응답 또는 상담원 전환 |
| LLM 장애 | fallback model 또는 상담원 전환 |
| Vector DB 장애 | 정적 FAQ fallback |
| Billing 장애 | ledger pending 후 재처리 |
| Channel 장애 | retry queue |

가장 중요한 원칙:

```text
PII 장애 시 fail-open 금지.
반드시 fail-closed.
```

---

## 11. 배포 단계

## 11.1 Local

- docker-compose local
- 개발자 PC 실행

## 11.2 Dev

- shared dev server
- 테스트용 API Key
- mock LLM 가능

## 11.3 Staging

- 실제 LLM 연동
- 실제 channel sandbox
- 운영 DB와 분리

## 11.4 Production

- HTTPS
- Secret Manager
- DB backup
- monitoring
- alert
- autoscaling

---

## 12. 완료 기준

MVP 인프라 완료 기준:

```text
1. docker-compose로 모든 핵심 서비스가 실행된다.
2. backend에서 postgres/redis/pii-service/agent-runtime/vector-db에 접근할 수 있다.
3. pii-service와 agent-runtime은 외부에 직접 노출되지 않는다.
4. local 환경에서 웹챗 → backend → PII → Agent → 응답 흐름이 동작한다.
5. 기본 로그와 health check가 구성된다.
```
