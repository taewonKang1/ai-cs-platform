# 02. System Architecture

## 1. 문서 목적

이 문서는 `AI CS Platform`의 시스템 아키텍처를 정의한다.  
전체 서버 구성, 모듈 역할, 데이터 흐름, 배포 구조, 확장 전략, 장애 대응 방식을 설명한다.

---

## 2. 아키텍처 방향

이 프로젝트는 다음 원칙을 따른다.

```text
1. 웹 기반 SaaS
2. API-first
3. 멀티테넌트
4. RAG 우선
5. Agent는 단계적 도입
6. Spring Boot와 FastAPI 분리
7. 회사별 데이터 격리
8. 외부 채널은 Adapter 구조로 확장
```

---

## 3. 전체 아키텍처

```text
[Customer Browser]
      │
      │ widget.js
      ▼
[Frontend Widget]
      │
      │ REST / SSE
      ▼
[Spring Boot Backend]
      │
      ├──────────────► [PostgreSQL]
      │                    └─ companies, users, conversations, messages, documents
      │
      ├──────────────► [Redis]
      │                    └─ cache, rate limit, session, callback state
      │
      └──────────────► [FastAPI AI Server]
                              │
                              ├─ LangChain RAG
                              ├─ LangGraph Agent Flow
                              ├─ Embedding Model
                              ├─ LLM Provider
                              └─ Vector Store
                                    ├─ Chroma
                                    ├─ pgvector
                                    └─ Qdrant
```

관리자 화면:

```text
[Company Admin / Agent]
      │
      ▼
[Frontend Admin]
      │
      ▼
[Spring Boot Backend]
      │
      ├─ PostgreSQL
      ├─ Redis
      └─ FastAPI AI Server
```

외부 채널 확장:

```text
[Kakao / Email / Naver TalkTalk / Instagram]
      │
      ▼
[Channel Adapter Layer]
      │
      ▼
[Spring Boot Backend]
      │
      ▼
[Unified Conversation DB]
```

---

## 4. 폴더/서비스 구성

```text
ai-cs-platform/
│
├─ backend-spring/
│   └─ 메인 비즈니스 서버
│
├─ ai-fastapi/
│   └─ AI/RAG/Intent 서버
│
├─ frontend-admin/
│   └─ 관리자 웹
│
├─ frontend-widget/
│   └─ 고객용 채팅 위젯
│
├─ infra/
│   └─ DB, Redis, Vector DB, Docker 설정
│
├─ docs/
│   └─ 설계 문서
│
└─ prompts/
    └─ AI 코딩 프롬프트
```

---

## 5. 서비스별 책임

## 5.1 Frontend Admin

담당:

- 로그인
- 상담 목록
- 상담 상세
- 문서 업로드
- AI 추천 답변 확인
- 회사 설정
- 위젯 코드 표시

비담당:

- 직접 DB 접근
- LLM 직접 호출
- company_id 직접 신뢰

---

## 5.2 Frontend Widget

담당:

- 고객 메시지 입력
- 상담방 생성 요청
- AI 답변 표시
- conversationId 유지
- companyId/widgetKey 전달

비담당:

- 인증 로직 직접 처리
- AI 직접 호출
- 타 회사 데이터 접근

---

## 5.3 Spring Boot Backend

담당:

- 인증/인가
- 회사/사용자 관리
- 상담방/메시지 저장
- 문서 메타데이터 관리
- AI 서버 호출
- 채널 Adapter 관리
- company_id 검증
- API rate limit 연동
- OpenAPI 문서 제공

Spring Boot는 서비스의 중심 서버다.

---

## 5.4 FastAPI AI Server

담당:

- 문서 파싱
- chunking
- embedding
- vector upsert/search
- RAG 답변 생성
- Intent 분류
- LangGraph 기반 처리 흐름
- LLM provider 추상화

FastAPI는 AI 실험과 확장을 빠르게 하기 위한 별도 서버다.

---

## 5.5 PostgreSQL

담당:

- 관계형 데이터 저장
- 회사/사용자/상담/메시지/문서 메타데이터
- 추후 pgvector 기반 벡터 검색
- company_id 기반 데이터 분리
- 필요 시 Row Level Security 적용

---

## 5.6 Redis

담당:

- 캐시
- rate limit
- 세션성 임시 데이터
- LLM 응답 캐시
- 카카오 콜백 대기 상태
- SSE 연결 상태 보조
- 중복 요청 방지

---

## 5.7 Vector Store

단계별 선택:

```text
개발/실험: Chroma
MVP/초기 실서비스: PostgreSQL + pgvector
확장/고성능 검색: Qdrant
```

---

## 6. 핵심 데이터 흐름

## 6.1 문서 업로드 흐름

```text
Company Admin
↓
Frontend Admin
↓
Spring Boot /api/documents/upload
↓
PostgreSQL에 문서 메타데이터 저장
↓
파일 스토리지 저장
↓
FastAPI /api/documents/index 호출
↓
문서 파싱
↓
chunk 분할
↓
embedding 생성
↓
Vector Store 저장
↓
문서 상태 READY 업데이트
```

중요:

- 문서 chunk에는 반드시 `company_id` metadata가 있어야 한다.
- 인덱싱 실패 시 문서 상태를 `FAILED`로 바꾼다.

---

## 6.2 고객 질문 처리 흐름

```text
Customer
↓
Widget
↓
Spring Boot /api/widget/messages
↓
conversation 생성 또는 조회
↓
고객 메시지 저장
↓
Intent 분류 요청
↓
FastAPI RAG 요청
↓
company_id 필터로 문서 검색
↓
LLM 답변 생성
↓
AI 메시지 저장
↓
Widget에 반환
```

---

## 6.3 상담원 답변 흐름

```text
Agent
↓
Frontend Admin
↓
Spring Boot /api/conversations/{id}/messages
↓
권한 및 company_id 검증
↓
메시지 저장
↓
고객 채널로 전송
```

웹 위젯이면 즉시 반환 또는 polling/SSE로 전달한다.  
카카오톡이면 Kakao Adapter를 통해 전송한다.

---

## 6.4 상담원 전환 흐름

```text
AI confidence 낮음
또는
사용자가 상담원 요청
또는
위험 Intent 감지
↓
conversation.status = WAITING_AGENT
↓
관리자 화면 상담 목록에 표시
↓
상담원 배정
```

---

## 7. 모듈 구조: Spring Boot

추천 패키지 구조:

```text
com.aics.platform
│
├─ common
│   ├─ response
│   ├─ exception
│   ├─ config
│   └─ security
│
├─ auth
├─ company
├─ user
├─ conversation
├─ message
├─ document
├─ ai
│   └─ client
│
└─ channel
    ├─ webchat
    ├─ kakao
    └─ common
```

---

## 8. 모듈 구조: FastAPI

추천 구조:

```text
ai-fastapi/
│
├─ app/
│   ├─ main.py
│   ├─ api/
│   ├─ core/
│   ├─ services/
│   ├─ vectorstore/
│   ├─ schemas/
│   ├─ prompts/
│   └─ utils/
│
├─ data/
│   ├─ uploads/
│   └─ chroma/
│
└─ tests/
```

---

## 9. 멀티테넌트 아키텍처

기본 전략:

```text
모든 주요 테이블에 company_id 컬럼 추가
모든 API에서 company_id 검증
모든 vector search에서 company_id 필터 적용
```

추후 강화:

```text
PostgreSQL Row Level Security
DB role 분리
회사별 encryption key
회사별 vector collection 또는 namespace
```

---

## 10. API 통신 방식

### 10.1 Frontend → Spring Boot

- REST API
- JWT Authorization Header
- Widget은 widgetKey 사용
- 추후 SSE 지원

### 10.2 Spring Boot → FastAPI

- 내부 REST API
- 내부 API Key 또는 mTLS 고려
- timeout 설정
- retry 제한
- circuit breaker 고려

### 10.3 Spring Boot → External Channel

- Adapter 패턴
- 채널별 API/Webhook 차이를 내부 메시지 모델로 변환

공통 내부 메시지 모델:

```json
{
  "companyId": 1,
  "channel": "WEB",
  "externalCustomerId": "guest_123",
  "conversationId": "conv_123",
  "senderType": "CUSTOMER",
  "content": "환불 가능한가요?"
}
```

---

## 11. 장애 대응

### 11.1 AI 서버 장애

처리:

```text
메시지는 저장
AI 답변 실패 상태 기록
상담원 연결
사용자에게 안내 메시지 반환
```

### 11.2 Vector DB 장애

처리:

```text
RAG 답변 중단
기본 fallback 응답
상담원 연결
```

### 11.3 LLM Provider 장애

처리:

```text
다른 provider fallback
또는 상담원 연결
```

### 11.4 PostgreSQL 장애

처리:

```text
서비스 핵심 장애
로그 저장
운영자 알림
```

---

## 12. 보안 아키텍처

필수:

- JWT 인증
- RBAC
- company_id 검증
- widgetKey 검증
- 파일 업로드 검증
- prompt injection 대응
- 민감정보 마스킹
- API rate limit
- 내부 API 인증
- 로그에 개인정보 최소 저장

AI 보안:

```text
LLM에게 시스템 권한 없음
검색 context 제한
타 회사 context 차단
도구 호출은 allowlist 기반
Agent는 사람 승인 단계 포함
```

---

## 13. 배포 아키텍처

MVP 로컬:

```text
Docker Compose
├─ PostgreSQL
├─ Redis
├─ Chroma or Qdrant
├─ FastAPI
└─ Spring Boot
```

초기 클라우드:

```text
Frontend: Vercel / Netlify
Spring Boot: Render / Railway / AWS ECS
FastAPI: Render / Railway / AWS ECS
DB: Managed PostgreSQL
Redis: Managed Redis
Vector: pgvector or Qdrant Cloud
```

상용 확장:

```text
AWS ECS/EKS
RDS PostgreSQL
ElastiCache Redis
Qdrant Cloud
S3 file storage
CloudWatch/Grafana
```

---

## 14. 기술 선택 근거

- Spring Boot: 안정적인 백엔드와 인증/권한/DB 처리에 적합
- FastAPI: AI/RAG 실험과 Python 생태계 활용에 적합
- PostgreSQL: 일반 데이터와 pgvector 확장 가능
- Redis: rate limit, 캐시, 세션성 데이터에 적합
- LangChain: RAG 파이프라인 구성에 적합
- LangGraph: 상태 기반 Agent와 human-in-the-loop에 적합
- Qdrant: metadata filtering과 확장형 벡터 검색에 적합

---

## 15. 참고 자료

- Spring Boot: https://spring.io/projects/spring-boot
- FastAPI: https://fastapi.tiangolo.com/
- LangGraph: https://docs.langchain.com/oss/python/langgraph/overview
- LangChain Retrieval: https://docs.langchain.com/oss/python/langchain/retrieval
- pgvector: https://github.com/pgvector/pgvector
- Qdrant Filtering: https://qdrant.tech/documentation/search/filtering/
- PostgreSQL Row Security: https://www.postgresql.org/docs/current/ddl-rowsecurity.html
- Redis Rate Limiting: https://redis.io/docs/latest/develop/use-cases/rate-limiter/
