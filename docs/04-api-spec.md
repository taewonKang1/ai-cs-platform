# 04. API Specification

## 1. 문서 목적

이 문서는 `AI CS Platform`의 API 설계 기준과 주요 API 명세를 정의한다.  
MVP 단계에서 필요한 Spring Boot API, FastAPI AI API, Widget API, 관리자 API를 포함한다.

---

## 2. API 설계 원칙

### 2.1 API-first

화면보다 API를 먼저 안정적으로 설계한다.

```text
Frontend Admin
Frontend Widget
External Channel Adapter
```

모두 같은 backend API를 사용하도록 한다.

### 2.2 REST 중심

MVP에서는 REST API를 기본으로 한다.  
실시간성이 필요한 기능은 추후 SSE 또는 WebSocket으로 확장한다.

### 2.3 OpenAPI 문서화

Spring Boot와 FastAPI 모두 OpenAPI 문서를 제공한다.

예상 URL:

```text
Spring Boot:
http://localhost:8080/swagger-ui/index.html

FastAPI:
http://localhost:8000/docs
http://localhost:8000/redoc
```

### 2.4 표준 응답 포맷

모든 Spring Boot API는 공통 응답 형식을 사용한다.

```json
{
  "success": true,
  "data": {},
  "error": null
}
```

오류:

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "CONVERSATION_NOT_FOUND",
    "message": "상담방을 찾을 수 없습니다."
  }
}
```

---

## 3. 인증 방식

## 3.1 관리자/상담원 API

JWT 사용.

Header:

```http
Authorization: Bearer {accessToken}
```

## 3.2 Widget API

Widget은 로그인 사용자가 아니므로 `companyId`와 `widgetKey`를 사용한다.

Header 또는 Body:

```json
{
  "companyId": 1,
  "widgetKey": "abc123"
}
```

보안 강화:

- allowed_domains 검증
- widgetKey rotate 가능
- rate limit 적용

## 3.3 Spring Boot → FastAPI 내부 API

내부 API Key를 사용한다.

Header:

```http
X-Internal-Api-Key: {internal_api_key}
```

---

## 4. API Prefix

```text
Spring Boot:
/api

FastAPI:
/api/ai
```

권장 구분:

```text
/api/auth
/api/companies
/api/users
/api/conversations
/api/messages
/api/documents
/api/widget
/api/ai-proxy
/api/channels
```

FastAPI:

```text
/api/ai/documents
/api/ai/rag
/api/ai/intent
/api/ai/health
```

---

## 5. Auth API

## 5.1 회원가입

```http
POST /api/auth/signup
```

Request:

```json
{
  "companyName": "ABC 쇼핑몰",
  "email": "admin@example.com",
  "password": "password1234",
  "name": "관리자"
}
```

Response:

```json
{
  "success": true,
  "data": {
    "companyId": 1,
    "userId": 1,
    "email": "admin@example.com"
  },
  "error": null
}
```

처리:

```text
회사 생성
관리자 계정 생성
기본 Intent 생성
기본 widgetKey 생성
```

---

## 5.2 로그인

```http
POST /api/auth/login
```

Request:

```json
{
  "email": "admin@example.com",
  "password": "password1234"
}
```

Response:

```json
{
  "success": true,
  "data": {
    "accessToken": "...",
    "refreshToken": "...",
    "user": {
      "id": 1,
      "companyId": 1,
      "email": "admin@example.com",
      "role": "COMPANY_ADMIN"
    }
  },
  "error": null
}
```

---

## 6. Company API

## 6.1 내 회사 조회

```http
GET /api/companies/me
Authorization: Bearer {token}
```

Response:

```json
{
  "success": true,
  "data": {
    "id": 1,
    "name": "ABC 쇼핑몰",
    "slug": "abc-shop",
    "plan": "BASIC",
    "status": "ACTIVE"
  },
  "error": null
}
```

---

## 7. Document API

## 7.1 문서 업로드

```http
POST /api/documents/upload
Content-Type: multipart/form-data
Authorization: Bearer {token}
```

Form Data:

```text
file: refund-policy.pdf
title: 환불 정책
```

Response:

```json
{
  "success": true,
  "data": {
    "documentId": 10,
    "status": "UPLOADED"
  },
  "error": null
}
```

처리 흐름:

```text
파일 검증
파일 저장
documents row 생성
FastAPI 인덱싱 요청
상태 INDEXING
```

---

## 7.2 문서 목록 조회

```http
GET /api/documents
Authorization: Bearer {token}
```

Response:

```json
{
  "success": true,
  "data": [
    {
      "id": 10,
      "title": "환불 정책",
      "fileName": "refund-policy.pdf",
      "status": "READY",
      "chunkCount": 25,
      "createdAt": "2026-05-04T10:00:00"
    }
  ],
  "error": null
}
```

---

## 7.3 문서 삭제

```http
DELETE /api/documents/{documentId}
Authorization: Bearer {token}
```

주의:

- company_id 검증 필수
- DB soft delete
- Vector Store에서도 해당 document_id chunk 삭제 요청

---

## 8. Conversation API

## 8.1 상담 목록 조회

```http
GET /api/conversations?status=OPEN&page=0&size=20
Authorization: Bearer {token}
```

Response:

```json
{
  "success": true,
  "data": {
    "content": [
      {
        "id": 100,
        "channel": "WEB",
        "customerId": "guest_123",
        "status": "AI_HANDLING",
        "lastMessage": "환불 가능한가요?",
        "lastMessageAt": "2026-05-04T10:30:00"
      }
    ],
    "page": 0,
    "size": 20,
    "totalElements": 1
  },
  "error": null
}
```

---

## 8.2 상담 상세 조회

```http
GET /api/conversations/{conversationId}
Authorization: Bearer {token}
```

검증:

```text
conversation.company_id == user.company_id
```

---

## 8.3 상담 상태 변경

```http
PATCH /api/conversations/{conversationId}/status
Authorization: Bearer {token}
```

Request:

```json
{
  "status": "RESOLVED"
}
```

---

## 8.4 상담원 배정

```http
PATCH /api/conversations/{conversationId}/assign
Authorization: Bearer {token}
```

Request:

```json
{
  "agentId": 5
}
```

---

## 9. Message API

## 9.1 상담 메시지 조회

```http
GET /api/conversations/{conversationId}/messages
Authorization: Bearer {token}
```

Response:

```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "senderType": "CUSTOMER",
      "content": "환불 가능한가요?",
      "createdAt": "2026-05-04T10:00:00"
    },
    {
      "id": 2,
      "senderType": "AI",
      "content": "환불 정책에 따르면...",
      "aiGenerated": true,
      "intentName": "REFUND_POLICY",
      "createdAt": "2026-05-04T10:00:05"
    }
  ],
  "error": null
}
```

---

## 9.2 상담원 메시지 전송

```http
POST /api/conversations/{conversationId}/messages
Authorization: Bearer {token}
```

Request:

```json
{
  "content": "확인 후 안내드리겠습니다."
}
```

처리:

```text
company_id 검증
message 저장
채널로 전송
conversation last_message_at 갱신
```

---

## 10. Widget API

## 10.1 위젯 상담 시작

```http
POST /api/widget/conversations
```

Request:

```json
{
  "companyId": 1,
  "widgetKey": "abc123",
  "customerId": "guest_123"
}
```

Response:

```json
{
  "success": true,
  "data": {
    "conversationId": 100
  },
  "error": null
}
```

---

## 10.2 위젯 메시지 전송

```http
POST /api/widget/messages
```

Request:

```json
{
  "companyId": 1,
  "widgetKey": "abc123",
  "conversationId": 100,
  "customerId": "guest_123",
  "content": "환불 가능한가요?"
}
```

Response:

```json
{
  "success": true,
  "data": {
    "conversationId": 100,
    "customerMessageId": 200,
    "aiMessage": {
      "id": 201,
      "content": "환불 정책에 따르면 결제 후 7일 이내...",
      "intentName": "REFUND_POLICY",
      "confidence": 0.86
    }
  },
  "error": null
}
```

---

## 10.3 SSE 스트리밍 답변

추후 확장:

```http
GET /api/widget/conversations/{conversationId}/stream
```

Event 예:

```text
event: token
data: {"text":"환불"}

event: token
data: {"text":" 정책에"}

event: done
data: {"messageId":201}
```

---

## 11. AI Proxy API: Spring Boot

Spring Boot에서 FastAPI를 감싸는 API다.

```http
POST /api/ai-proxy/ask
Authorization: Bearer {token}
```

Request:

```json
{
  "conversationId": 100,
  "question": "환불 가능한가요?"
}
```

Response:

```json
{
  "success": true,
  "data": {
    "answer": "환불 정책에 따르면...",
    "intentName": "REFUND_POLICY",
    "confidence": 0.86,
    "sources": [
      {
        "documentId": 10,
        "chunkId": 100,
        "title": "환불 정책"
      }
    ]
  },
  "error": null
}
```

---

## 12. FastAPI AI API

## 12.1 Health Check

```http
GET /api/ai/health
```

Response:

```json
{
  "status": "ok"
}
```

---

## 12.2 문서 인덱싱

```http
POST /api/ai/documents/index
X-Internal-Api-Key: {key}
```

Request:

```json
{
  "companyId": 1,
  "documentId": 10,
  "filePath": "/data/uploads/refund-policy.pdf",
  "title": "환불 정책"
}
```

Response:

```json
{
  "documentId": 10,
  "status": "READY",
  "chunkCount": 25
}
```

---

## 12.3 RAG 질문

```http
POST /api/ai/rag/ask
X-Internal-Api-Key: {key}
```

Request:

```json
{
  "companyId": 1,
  "conversationId": 100,
  "question": "환불 가능한가요?",
  "topK": 5
}
```

Response:

```json
{
  "answer": "환불 정책에 따르면...",
  "intentName": "REFUND_POLICY",
  "confidence": 0.86,
  "sources": [
    {
      "documentId": 10,
      "chunkId": 100,
      "title": "환불 정책",
      "score": 0.91
    }
  ],
  "modelName": "gpt-4.1-mini",
  "latencyMs": 3200
}
```

---

## 12.4 Intent 분류

```http
POST /api/ai/intent/classify
X-Internal-Api-Key: {key}
```

Request:

```json
{
  "companyId": 1,
  "message": "환불해 주세요."
}
```

Response:

```json
{
  "intentName": "REFUND_REQUEST",
  "confidence": 0.92,
  "handlingType": "HUMAN_HANDOFF",
  "reason": "고객이 단순 정책 문의가 아니라 실제 환불 처리를 요청함"
}
```

---

## 13. 오류 코드

공통 오류:

```text
AUTH_REQUIRED
INVALID_TOKEN
FORBIDDEN
COMPANY_NOT_FOUND
DOCUMENT_NOT_FOUND
CONVERSATION_NOT_FOUND
MESSAGE_NOT_FOUND
INVALID_WIDGET_KEY
AI_SERVER_ERROR
RAG_CONTEXT_NOT_FOUND
FILE_TOO_LARGE
UNSUPPORTED_FILE_TYPE
RATE_LIMIT_EXCEEDED
```

---

## 14. 보안 체크리스트

모든 API에 적용:

```text
인증 필요 여부 확인
role 확인
company_id 검증
입력값 validation
파일 업로드 제한
rate limit
민감정보 로그 금지
object id 조작 방지
```

특히 다음 API는 BOLA 방지가 필수다.

```text
GET /api/conversations/{id}
GET /api/documents/{id}
DELETE /api/documents/{id}
GET /api/conversations/{id}/messages
```

---

## 15. 참고 자료

- OpenAPI 3.1: https://swagger.io/specification/
- FastAPI OpenAPI Docs: https://fastapi.tiangolo.com/reference/openapi/docs/
- FastAPI Features: https://fastapi.tiangolo.com/features/
- OWASP API Security Top 10: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
- OWASP BOLA: https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/
