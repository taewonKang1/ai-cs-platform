# frontend-widget/ — 쇼핑몰 웹챗 위젯 설계

## 1. 역할 정의

`frontend-widget/`은 쇼핑몰 사이트에 삽입되는 고객용 채팅 위젯이다.

목표:

1. 쇼핑몰 고객이 쉽게 질문한다.
2. AI 답변을 빠르게 보여준다.
3. 답변 중 상태를 표시한다.
4. 상담원 전환 상태를 표시한다.
5. tenant_id 기반으로 고객사별 설정을 적용한다.

---

## 2. 삽입 방식

최종 목표:

```html
<script
  src="https://cdn.yourservice.com/widget-loader.js"
  data-tenant-id="mall_001">
</script>
```

추가 옵션:

```html
<script
  src="https://cdn.yourservice.com/widget-loader.js"
  data-tenant-id="mall_001"
  data-locale="ko-KR"
  data-position="bottom-right">
</script>
```

---

## 3. 폴더 구조

```text
frontend-widget/
├─ src/
│  ├─ main.tsx
│  ├─ widget.tsx
│  ├─ embed.ts
│  ├─ components/
│  ├─ api/
│  ├─ state/
│  ├─ types/
│  └─ styles/
├─ public/widget-loader.js
├─ package.json
└─ README.md
```

---

## 4. 컴포넌트 설계

```text
components/
├─ ChatButton.tsx
├─ ChatWindow.tsx
├─ MessageList.tsx
├─ MessageBubble.tsx
├─ MessageInput.tsx
├─ TypingIndicator.tsx
├─ HandoffNotice.tsx
├─ ErrorNotice.tsx
└─ QuickReplyButtons.tsx
```

## 4.1 ChatButton

- 우측 하단 floating button
- unread count 표시 가능
- 모바일 대응

## 4.2 ChatWindow

- 헤더: 쇼핑몰명/상태
- 메시지 영역
- 입력창
- 상담원 연결 상태

## 4.3 MessageInput

- Enter 전송
- Shift+Enter 줄바꿈
- 전송 중 중복 클릭 방지
- 긴 메시지 제한

## 4.4 TypingIndicator

AI 응답 대기 중 표시.

예시:

```text
문의 내용을 확인하고 있어요...
```

## 4.5 HandoffNotice

상담원 전환 시 표시.

예시:

```text
상담원에게 연결 중입니다. 이전 대화 내용은 상담원에게 전달됩니다.
```

---

## 5. API 흐름

## 5.1 메시지 전송

```http
POST /api/v1/messages/ingest
```

요청:

```json
{
  "tenant_id": "mall_001",
  "channel": "WEB_CHAT",
  "external_customer_id": "anonymous_abc",
  "conversation_id": "conv_001",
  "message": {
    "text": "배송 언제 와요?"
  }
}
```

응답:

```json
{
  "accepted": true,
  "conversation_id": "conv_001",
  "trace_id": "trc_001",
  "status": "PROCESSING"
}
```

## 5.2 답변 수신 방식

MVP:

- 요청-응답 방식으로 AI reply 반환

고도화:

- SSE 또는 WebSocket streaming

추천:

```text
MVP: HTTP polling 또는 단순 response
2차: SSE streaming
3차: WebSocket 상담원 실시간 채팅
```

---

## 6. 사용자 경험 설계

목표 응답 체감 시간:

| 이벤트 | 목표 시간 |
|---|---:|
| 접수 표시 | 0.3초 이내 |
| 답변 작성 중 표시 | 0.5초 이내 |
| 단순 FAQ 답변 | 2~4초 |
| 일반 RAG 답변 | 3~6초 |
| 상담원 전환 | 2~5초 |

고객에게 아무것도 안 보이는 시간을 줄여야 한다.

---

## 7. 오류 처리

| 상황 | 고객 표시 |
|---|---|
| PII 서버 장애 | 상담원에게 연결하겠습니다 |
| AI 응답 실패 | 정확한 확인을 위해 상담원에게 연결하겠습니다 |
| Credit 소진 | 현재 상담원에게 연결해드리겠습니다 |
| 네트워크 오류 | 메시지 전송에 실패했습니다. 다시 시도해주세요 |

주의:

- 최종 고객에게 “고객사가 Credit을 다 썼다”라고 표시하지 않는다.
- 내부 과금/장애 사유는 고객에게 노출하지 않는다.

---

## 8. 보안 주의사항

- widget에 민감 API Key를 넣지 않는다.
- public widget key와 server API Key를 분리한다.
- CORS origin 제한.
- tenant_id 조작 방지.
- rate limit 적용.
- XSS 방지: 메시지 HTML escape 필수.
- 파일 업로드는 MVP 제외.

---

## 9. MVP 개발 우선순위

1. ChatButton
2. ChatWindow
3. MessageInput
4. MessageList
5. backend 메시지 전송 연동
6. AI 답변 표시
7. TypingIndicator
8. HandoffNotice
9. 기본 오류 처리
10. 삽입 스크립트 생성

---

## 10. 완료 기준

```text
1. 테스트 HTML에 widget-loader.js를 삽입할 수 있다.
2. 고객이 메시지를 입력하면 backend로 전송된다.
3. AI 답변이 채팅창에 표시된다.
4. 상담원 전환 상태가 표시된다.
5. 네트워크 오류와 AI 오류가 사용자에게 안전하게 표시된다.
```
