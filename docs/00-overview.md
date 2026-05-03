# 00. AI CS Platform Overview

## 1. 문서 목적

이 문서는 `AI CS Platform` 프로젝트의 전체 개요를 정의한다.  
프로젝트의 목적, 문제 정의, 핵심 사용자, 서비스 범위, 기술 방향, MVP 목표를 한 문서에서 이해할 수 있도록 정리한다.

---

## 2. 프로젝트 한 줄 정의

> 고객사의 FAQ, 정책 문서, 상품 설명서, 상담 기록을 기반으로 고객 문의에 AI가 답변하고, 상담사가 이를 관리할 수 있는 웹 기반 B2B AI CS SaaS 플랫폼.

---

## 3. 해결하려는 문제

일반적인 고객지원 업무에는 다음 문제가 있다.

1. 반복 문의가 많다.
2. 상담원이 같은 답변을 계속 작성한다.
3. 신규 상담원이 회사 정책을 빠르게 익히기 어렵다.
4. 고객사마다 FAQ, 환불 정책, 배송 정책, 상품 정보가 다르다.
5. 카카오톡, 웹채팅, 이메일 등 채널이 흩어져 있다.
6. 상담 데이터가 쌓여도 문의 유형 분석에 활용되지 않는다.
7. AI 챗봇을 붙이고 싶어도 회사별 데이터 분리, 보안, 연동이 어렵다.

이 프로젝트는 위 문제를 해결하기 위해 다음 구조를 제공한다.

```text
고객 질문
↓
회사별 지식베이스 검색
↓
RAG 기반 AI 답변 생성
↓
상담 이력 저장
↓
관리자/상담원 화면에서 확인
↓
필요 시 상담원이 개입
```

---

## 4. 핵심 가치

### 4.1 고객사 입장

- 반복 CS 문의 자동화
- 상담원 업무량 감소
- 회사 정책 기반의 일관된 답변 제공
- 상담 이력 통합 관리
- 문의 유형 분석
- 신규 상담원 교육 비용 감소

### 4.2 고객 입장

- 빠른 답변
- 24시간 문의 가능
- 정책/배송/환불 등 자주 묻는 질문 즉시 해결
- 필요 시 상담원 연결 가능

### 4.3 서비스 운영자 입장

- 고객사별 SaaS 과금 가능
- 메시지 사용량 기반 요금제 설계 가능
- 카카오톡/이메일/네이버톡톡 등 외부 채널 확장 가능
- Enterprise 커스텀 구축 옵션 판매 가능

---

## 5. 서비스 형태

이 프로젝트는 데스크톱 앱이 아니라 **웹 기반 SaaS**를 목표로 한다.

```text
고객사 관리자
→ 웹 관리자 페이지 접속

상담원
→ 웹 상담 대시보드 접속

고객
→ 고객사 사이트의 채팅 위젯 또는 카카오톡 채널에서 문의

AI 서버
→ RAG/Intent/Agent 기능 처리
```

---

## 6. 전체 구성 요소

```text
AI CS Platform
│
├─ frontend-admin
│   └─ 고객사 관리자/상담원 웹 대시보드
│
├─ frontend-widget
│   └─ 고객사 홈페이지에 삽입되는 고객용 채팅 위젯
│
├─ backend-spring
│   └─ 회원, 회사, 권한, 상담, 메시지, 문서, 채널 연동 관리
│
├─ ai-fastapi
│   └─ RAG, 임베딩, 벡터 검색, Intent 분류, AI 답변 생성
│
├─ PostgreSQL
│   └─ 회사, 사용자, 상담방, 메시지, 문서 메타데이터 저장
│
├─ Vector Store
│   └─ Chroma, pgvector 또는 Qdrant
│
└─ Redis
    └─ 캐시, 세션, rate limit, 콜백 대기 상태 관리
```

---

## 7. 핵심 기능

### 7.1 고객사 관리

- 회사 워크스페이스 생성
- 회사별 관리자/상담원 계정 관리
- 회사별 요금제 설정
- 회사별 채팅 위젯 키 발급

### 7.2 문서 기반 AI 답변

- PDF/TXT/FAQ 업로드
- 문서 chunk 분할
- 임베딩 생성
- 벡터DB 저장
- 질문과 관련된 문서 검색
- LLM 답변 생성

### 7.3 상담 관리

- 상담방 생성
- 메시지 저장
- 상담 상태 관리
- 상담원 배정
- AI 답변 추천
- 상담원 수동 답변

### 7.4 Intent 분류

- 배송 문의
- 환불 정책 문의
- 환불 요청
- 결제 문제
- 로그인 문제
- 상담사 연결 요청
- 기타/의도 불명확

### 7.5 채널 연동

초기:

- 웹 채팅 위젯

확장:

- 카카오톡 챗봇 스킬
- 카카오 상담톡
- 이메일
- 네이버톡톡
- 인스타 DM

---

## 8. MVP 범위

초기 MVP는 다음 범위까지만 구현한다.

```text
1. FastAPI RAG 서버
2. 문서 업로드
3. 질문 기반 AI 답변
4. Spring Boot 상담/메시지 API
5. React 관리자 페이지
6. React 채팅 위젯
7. 회사별 company_id 기반 데이터 분리
```

초기에는 다음 기능을 제외한다.

```text
카카오톡 상담톡
결제
요금제
복잡한 Agent
CRM/ERP 연동
고급 통계
운영 모니터링
```

---

## 9. 핵심 개발 원칙

### 9.1 멀티테넌트 우선

모든 핵심 데이터는 `company_id`를 가져야 한다.

```text
A 회사 질문에 B 회사 문서가 검색되면 안 된다.
A 회사 상담원이 B 회사 상담방을 보면 안 된다.
```

### 9.2 RAG 우선, Agent는 나중

초기에는 안정적인 RAG Chain부터 만든다.  
Agent는 주문 조회, 환불 접수, 상담 티켓 생성 등 도구 호출이 필요해지는 단계에서 도입한다.

### 9.3 자동응답과 상담원 확인 분리

모든 질문을 AI가 자동으로 답하면 위험하다.

```text
단순 FAQ → 자동응답 가능
환불/결제/계정 문제 → AI 추천 + 상담원 확인
불확실한 질문 → 상담원 연결
민감정보 포함 → 상담원 연결
```

### 9.4 API-first

프론트 화면보다 API를 먼저 안정적으로 설계한다.  
관리자 페이지, 위젯, 외부 채널은 모두 같은 API를 사용하도록 한다.

---

## 10. 추천 기술 방향

### MVP

```text
Frontend:
React + TypeScript + Vite

Backend:
Spring Boot 3.5.x + PostgreSQL

AI:
FastAPI + LangChain + Chroma

Infra:
Docker Compose
```

### 실서비스 준비

```text
PostgreSQL + pgvector
Redis
SSE Streaming
OpenAPI 문서화
company_id 기반 권한 검증
```

### 고도화

```text
Qdrant
LangGraph
LangSmith 또는 OpenTelemetry
카카오톡/이메일 채널 연동
요금제/결제
MCP 기반 외부 도구 연동
```

---

## 11. 최종 목표 시나리오

```text
고객사가 가입한다.
↓
회사 워크스페이스가 자동 생성된다.
↓
관리자가 FAQ/PDF/정책 문서를 업로드한다.
↓
AI 서버가 문서를 chunking하고 임베딩한다.
↓
벡터DB에 회사별 문서가 저장된다.
↓
고객사 사이트에 채팅 위젯 코드를 삽입한다.
↓
고객이 질문한다.
↓
AI가 회사 문서에서 관련 내용을 검색한다.
↓
답변을 생성한다.
↓
상담 이력이 관리자 페이지에 저장된다.
↓
필요하면 상담원이 개입한다.
```

---

## 12. 참고 자료

- Spring Boot: https://spring.io/projects/spring-boot
- React Versions: https://react.dev/versions
- FastAPI: https://fastapi.tiangolo.com/
- LangChain Retrieval: https://docs.langchain.com/oss/python/langchain/retrieval
- LangGraph: https://docs.langchain.com/oss/python/langgraph/overview
- pgvector: https://github.com/pgvector/pgvector
- Qdrant: https://qdrant.tech/documentation/
- OWASP LLM Top 10: https://owasp.org/www-project-top-10-for-large-language-model-applications/
- OWASP API Security Top 10: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
