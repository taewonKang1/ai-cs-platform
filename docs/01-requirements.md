# 01. Requirements Specification

## 1. 문서 목적

이 문서는 `AI CS Platform`의 요구사항을 정의한다.  
기능 요구사항, 비기능 요구사항, 사용자 역할, MVP 범위, 제외 범위, 보안 요구사항을 명확히 정리한다.

---

## 2. 사용자 역할

### 2.1 Platform Admin

서비스 운영자다.

권한:

- 전체 고객사 조회
- 고객사 상태 관리
- 요금제 관리
- 장애/로그 확인
- 시스템 설정 관리

MVP에서는 최소 구현 대상이 아니다.

---

### 2.2 Company Admin

고객사 관리자다.

권한:

- 회사 설정 관리
- 상담원 초대/관리
- 문서 업로드
- 위젯 코드 확인
- 상담 내역 조회
- AI 답변 정책 설정
- Intent 관리

---

### 2.3 Agent

고객사 상담원이다.

권한:

- 상담 목록 조회
- 상담 상세 조회
- 고객 메시지 확인
- AI 추천 답변 확인
- 직접 답변 작성
- 상담 상태 변경

---

### 2.4 Customer

고객사 사이트 방문자 또는 카카오톡 문의 고객이다.

권한:

- 채팅 위젯에서 문의
- AI 답변 수신
- 상담원 연결 요청

고객은 서비스 관리자 페이지에 로그인하지 않는다.

---

## 3. MVP 기능 요구사항

## 3.1 회사 관리

### REQ-COMPANY-001: 회사 생성

Company Admin 가입 시 회사 워크스페이스가 생성되어야 한다.

필수 데이터:

```text
company_id
company_name
plan
status
created_at
```

### REQ-COMPANY-002: 회사별 데이터 분리

모든 주요 데이터는 `company_id`를 기준으로 분리되어야 한다.

적용 대상:

- users
- documents
- conversations
- messages
- intents
- channel_accounts

---

## 3.2 사용자/인증

### REQ-AUTH-001: 회원가입

Company Admin은 이메일과 비밀번호로 가입할 수 있어야 한다.

### REQ-AUTH-002: 로그인

사용자는 JWT 기반으로 로그인해야 한다.

### REQ-AUTH-003: 권한 구분

최소 역할:

```text
COMPANY_ADMIN
AGENT
```

추후 확장:

```text
PLATFORM_ADMIN
VIEWER
```

### REQ-AUTH-004: company_id 검증

모든 API 요청은 로그인 사용자의 `company_id`와 요청 데이터의 `company_id`가 일치하는지 확인해야 한다.

---

## 3.3 문서 관리

### REQ-DOC-001: 문서 업로드

Company Admin은 PDF, TXT, FAQ 형식의 문서를 업로드할 수 있어야 한다.

MVP 허용 파일:

```text
.pdf
.txt
.md
.csv
```

### REQ-DOC-002: 문서 메타데이터 저장

업로드된 문서는 DB에 메타데이터가 저장되어야 한다.

필수 데이터:

```text
document_id
company_id
title
file_name
file_path
status
created_at
```

### REQ-DOC-003: 문서 인덱싱 요청

Spring Boot는 문서 업로드 후 FastAPI AI 서버에 인덱싱을 요청해야 한다.

### REQ-DOC-004: 문서 상태 관리

문서 상태는 다음 중 하나다.

```text
UPLOADED
INDEXING
READY
FAILED
DELETED
```

---

## 3.4 RAG 답변

### REQ-RAG-001: 질문 수신

고객 질문을 수신하면 시스템은 해당 회사의 문서만 검색해야 한다.

### REQ-RAG-002: 관련 문서 검색

AI 서버는 질문을 임베딩하고, Vector DB에서 유사한 문서 chunk를 검색해야 한다.

### REQ-RAG-003: 답변 생성

LLM은 검색된 context만 근거로 답변해야 한다.

### REQ-RAG-004: 모르는 내용 처리

검색 결과가 부족하거나 확신이 낮을 경우, AI는 임의 답변을 하지 않고 상담원 연결 또는 추가 확인 안내를 해야 한다.

예:

```text
현재 등록된 문서만으로는 정확한 답변이 어렵습니다. 상담원에게 연결해드릴게요.
```

---

## 3.5 상담 관리

### REQ-CONV-001: 상담방 생성

고객이 처음 메시지를 보내면 상담방이 생성되어야 한다.

필수 데이터:

```text
conversation_id
company_id
channel
customer_id
status
created_at
```

### REQ-CONV-002: 메시지 저장

모든 고객 메시지와 AI/상담원 답변은 저장되어야 한다.

### REQ-CONV-003: 상담 상태

상담 상태는 다음과 같다.

```text
OPEN
AI_HANDLING
WAITING_AGENT
AGENT_ASSIGNED
RESOLVED
CLOSED
```

### REQ-CONV-004: 상담원 전환

다음 조건에서는 상담원 전환이 가능해야 한다.

- AI confidence 낮음
- 사용자가 상담원 연결 요청
- 결제/환불/계정 등 민감 요청
- 욕설/불만/클레임 감지
- 정책 문서에 없는 질문

---

## 3.6 관리자 페이지

### REQ-ADMIN-001: 로그인 화면

관리자는 로그인할 수 있어야 한다.

### REQ-ADMIN-002: 상담 목록

상담 목록에서 다음 정보를 볼 수 있어야 한다.

```text
고객 식별자
채널
마지막 메시지
상태
담당 상담원
생성일
```

### REQ-ADMIN-003: 상담 상세

상담 상세에서 다음을 볼 수 있어야 한다.

```text
대화 내역
AI 추천 답변
참조 문서
상담 상태
답변 입력창
```

### REQ-ADMIN-004: 문서 업로드 화면

관리자는 문서를 업로드하고 상태를 확인할 수 있어야 한다.

---

## 3.7 고객용 채팅 위젯

### REQ-WIDGET-001: 위젯 표시

고객사 웹사이트 오른쪽 하단에 채팅 버튼이 표시되어야 한다.

### REQ-WIDGET-002: 메시지 전송

고객은 채팅창에서 메시지를 입력할 수 있어야 한다.

### REQ-WIDGET-003: companyId 식별

위젯은 `companyId`와 `widgetKey`를 사용해 고객사를 식별해야 한다.

### REQ-WIDGET-004: 상담방 유지

브라우저 세션 또는 localStorage를 통해 conversationId를 유지해야 한다.

---

## 3.8 Intent 분류

### REQ-INTENT-001: 기본 Intent 분류

MVP에서는 다음 Intent를 기본 제공한다.

```text
FAQ_QUESTION
REFUND_POLICY
REFUND_REQUEST
DELIVERY_TRACKING
PAYMENT_ISSUE
LOGIN_ISSUE
HUMAN_HANDOFF
SMALL_TALK
UNKNOWN
```

### REQ-INTENT-002: 처리 방식 매핑

Intent에 따라 처리 방식을 다르게 가져간다.

```text
FAQ_QUESTION → RAG
REFUND_POLICY → RAG
REFUND_REQUEST → 상담원 확인
DELIVERY_TRACKING → 추후 배송 API
HUMAN_HANDOFF → 상담원 연결
UNKNOWN → 상담원 연결 또는 재질문
```

---

## 4. 비기능 요구사항

## 4.1 성능

MVP 목표:

```text
웹 채팅 첫 응답: 1~2초 이내
RAG 답변 완료: 3~8초
관리자 API 응답: 1초 이내
문서 인덱싱: 비동기 처리 가능
```

## 4.2 보안

필수 보안 요구사항:

- JWT 인증
- Role 기반 접근 제어
- company_id 기반 데이터 접근 제어
- 파일 업로드 확장자 제한
- 파일 크기 제한
- 개인정보 마스킹 고려
- LLM prompt injection 방어
- RAG context에 타 회사 문서 포함 금지
- API rate limit 적용

## 4.3 멀티테넌트 격리

모든 조회/수정/삭제 API는 다음을 검증해야 한다.

```text
로그인 사용자의 company_id == 리소스의 company_id
```

API 보안에서는 사용자가 보낸 object id를 조작해 타인의 리소스에 접근하는 Broken Object Level Authorization 문제가 중요하다. 따라서 conversationId, documentId, messageId를 받을 때 반드시 company_id 검증이 필요하다.

## 4.4 신뢰성

- AI 서버 장애 시 fallback 메시지 제공
- 문서 인덱싱 실패 시 재시도 가능
- 메시지 저장 후 AI 호출
- AI 답변 실패 시 상담원 연결

## 4.5 확장성

초기에는 단일 서버 구조로 시작하되, 다음 분리가 가능해야 한다.

```text
Spring Boot
FastAPI
PostgreSQL
Redis
Vector DB
Frontend
```

## 4.6 관측성

추후 다음 로그를 남겨야 한다.

- API 요청 로그
- AI 요청/응답 로그
- 검색된 document chunk
- LLM token 사용량
- 응답 시간
- 오류율
- 상담원 전환율
- 사용자 만족도

---

## 5. 제외 범위

MVP에서 제외한다.

```text
카카오톡 상담톡 상용 연동
결제 시스템
요금제 자동 과금
CRM/ERP 연동
주문/배송 DB 연동
복잡한 Agent 도구 호출
MCP 연동
고급 통계 대시보드
모바일 앱
```

---

## 6. 수용 기준

MVP 완료 기준:

1. 회사 계정을 생성할 수 있다.
2. 회사별 문서를 업로드할 수 있다.
3. 문서가 인덱싱되어 RAG 검색 가능하다.
4. 고객 위젯에서 질문할 수 있다.
5. AI가 회사 문서를 기반으로 답변한다.
6. 상담 이력이 저장된다.
7. 관리자 페이지에서 상담 목록과 상세를 볼 수 있다.
8. A 회사 문서가 B 회사 답변에 사용되지 않는다.
9. 답변 불가 시 상담원 연결 상태로 전환된다.

---

## 7. 참고 자료

- OWASP API Security Top 10: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- OWASP BOLA: https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/
- OWASP LLM Top 10: https://owasp.org/www-project-top-10-for-large-language-model-applications/
- Redis Rate Limiting: https://redis.io/docs/latest/develop/use-cases/rate-limiter/
