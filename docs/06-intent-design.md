# 06. Intent Design

## 1. 문서 목적

이 문서는 `AI CS Platform`의 Intent 분류 설계를 정의한다.  
Intent의 개념, 기본 Intent 목록, 분류 방식, 처리 흐름, 상담 기록 기반 Intent 자동 생성 구조를 포함한다.

---

## 2. Intent 정의

Intent는 사용자의 발화에 담긴 목적이다.

예:

```text
"배송 언제 와요?" → DELIVERY_TRACKING
"환불하고 싶어요" → REFUND_REQUEST
"환불 규정 알려주세요" → REFUND_POLICY
"상담사 연결해줘" → HUMAN_HANDOFF
```

Intent는 고객 질문을 어떤 처리 방식으로 보낼지 결정하는 기준이다.

```text
고객 질문
↓
Intent 분류
↓
처리 방식 선택
↓
RAG / API 조회 / 상담원 연결 / 고정 답변
```

---

## 3. Intent가 필요한 이유

모든 질문을 RAG로 처리하면 안 된다.

예:

```text
"환불 규정 알려줘"
→ RAG 가능

"환불해 주세요"
→ 실제 업무 요청이므로 상담원 확인 필요

"내 주문 배송 어디까지 왔어?"
→ 배송 DB/API 조회 필요

"상담원 연결해줘"
→ 상담원 연결 처리
```

Intent는 질문의 종류에 따라 안전한 처리 방식을 선택하게 해준다.

---

## 4. 기본 Intent 목록

MVP 기본 Intent:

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

---

## 5. Intent 상세 정의

## 5.1 FAQ_QUESTION

일반적인 FAQ/정책/서비스 이용 방법 문의다.

예시:

```text
운영 시간이 어떻게 되나요?
회원가입은 어떻게 하나요?
서비스 이용 방법 알려주세요.
```

처리:

```text
RAG
```

자동응답:

```text
가능
```

---

## 5.2 REFUND_POLICY

환불 규정이나 조건을 묻는 질문이다.

예시:

```text
환불은 언제까지 가능한가요?
환불 규정 알려주세요.
사용 후에도 환불 되나요?
```

처리:

```text
RAG
```

자동응답:

```text
조건부 가능
```

주의:

- 단순 정책 안내만 가능
- 실제 환불 접수는 REFUND_REQUEST

---

## 5.3 REFUND_REQUEST

고객이 실제 환불 처리를 요청하는 경우다.

예시:

```text
환불해 주세요.
결제 취소하고 싶어요.
돈 돌려받고 싶습니다.
```

처리:

```text
HUMAN_HANDOFF
```

자동응답:

```text
비추천
```

기본 답변:

```text
환불 접수는 주문 정보 확인이 필요합니다. 상담원에게 연결해드릴게요.
```

---

## 5.4 DELIVERY_TRACKING

배송 상태나 도착 예정일 문의다.

예시:

```text
배송 언제 와요?
택배 어디까지 왔나요?
운송장 번호 알려주세요.
```

처리:

```text
MVP: RAG 또는 상담원 연결
추후: 배송 API 조회
```

---

## 5.5 PAYMENT_ISSUE

결제 실패, 중복 결제, 카드 승인 문제 등이다.

예시:

```text
결제가 안 돼요.
두 번 결제됐어요.
카드 승인 실패라고 떠요.
```

처리:

```text
HUMAN_HANDOFF
```

이유:

- 결제 정보는 민감하다.
- 실제 결제 내역 확인이 필요하다.

---

## 5.6 LOGIN_ISSUE

로그인, 비밀번호, 계정 접속 문제다.

예시:

```text
로그인이 안 돼요.
비밀번호를 잊어버렸어요.
계정이 잠겼어요.
```

처리:

```text
RAG + 상담원 연결 조건부
```

---

## 5.7 HUMAN_HANDOFF

고객이 상담원 연결을 직접 요청하는 경우다.

예시:

```text
상담사 연결해줘.
사람이랑 얘기하고 싶어요.
전화 상담 가능한가요?
```

처리:

```text
상담원 연결
```

---

## 5.8 SMALL_TALK

서비스 업무와 관련 없는 잡담이다.

예시:

```text
안녕
너 누구야?
오늘 날씨 어때?
```

처리:

```text
짧은 고정 답변 또는 서비스 안내
```

---

## 5.9 UNKNOWN

분류가 불확실한 경우다.

예시:

```text
그거 어떻게 돼요?
아까 말한 거요.
음...
```

처리:

```text
재질문 또는 상담원 연결
```

---

## 6. Intent 처리 방식

처리 유형:

```text
RAG
API_CALL
HUMAN_HANDOFF
STATIC_RESPONSE
UNKNOWN
```

매핑:

| Intent | Handling Type | 자동응답 |
|---|---|---|
| FAQ_QUESTION | RAG | 가능 |
| REFUND_POLICY | RAG | 조건부 가능 |
| REFUND_REQUEST | HUMAN_HANDOFF | 비추천 |
| DELIVERY_TRACKING | API_CALL | 추후 가능 |
| PAYMENT_ISSUE | HUMAN_HANDOFF | 비추천 |
| LOGIN_ISSUE | RAG/HUMAN_HANDOFF | 조건부 |
| HUMAN_HANDOFF | HUMAN_HANDOFF | 아니오 |
| SMALL_TALK | STATIC_RESPONSE | 가능 |
| UNKNOWN | UNKNOWN | 아니오 |

---

## 7. 분류 방식

## 7.1 MVP 방식

LLM 기반 분류를 사용한다.

Prompt:

```text
다음 고객 메시지를 아래 Intent 중 하나로 분류하라.

Intent 목록:
- FAQ_QUESTION
- REFUND_POLICY
- REFUND_REQUEST
- DELIVERY_TRACKING
- PAYMENT_ISSUE
- LOGIN_ISSUE
- HUMAN_HANDOFF
- SMALL_TALK
- UNKNOWN

고객 메시지:
{message}

JSON으로만 답하라:
{
  "intentName": "...",
  "confidence": 0.0,
  "reason": "..."
}
```

## 7.2 향후 방식

```text
임베딩 기반 예시 검색
+
LLM 분류
+
규칙 기반 override
```

예:

```text
"상담원", "사람", "직원" 포함 → HUMAN_HANDOFF 우선
"환불해", "취소해" → REFUND_REQUEST 우선
"환불 규정", "환불 가능" → REFUND_POLICY
```

---

## 8. Intent와 RAG의 관계

Intent는 RAG 이전에 실행된다.

```text
질문
↓
Intent 분류
↓
RAG 가능 여부 판단
↓
RAG 검색 또는 상담원 연결
```

예:

```text
REFUND_POLICY
→ RAG 검색

REFUND_REQUEST
→ RAG로 정책 참고 가능
→ 최종 처리는 상담원 연결

PAYMENT_ISSUE
→ RAG 답변보다 상담원 연결 우선
```

---

## 9. Intent Confidence 정책

기준:

```text
confidence >= 0.85
→ 자동 처리 가능

0.60 <= confidence < 0.85
→ AI 답변 추천 + 상담원 확인

confidence < 0.60
→ UNKNOWN 또는 상담원 연결
```

단, 다음 Intent는 confidence가 높아도 자동처리 제한:

```text
REFUND_REQUEST
PAYMENT_ISSUE
LOGIN_ISSUE
```

---

## 10. 상담 기록 기반 Intent 자동 생성

이 프로젝트의 차별화 기능이다.

과거 상담 기록을 분석해서 AI가 Intent 후보를 생성한다.

흐름:

```text
과거 상담 기록 수집
↓
개인정보 마스킹
↓
고객 질문 임베딩
↓
유사 질문 클러스터링
↓
LLM이 클러스터 분석
↓
Intent 후보 생성
↓
관리자 승인
↓
Intent Catalog 반영
```

---

## 11. Intent 자동 생성 결과 예시

```json
{
  "suggestedIntentName": "COUPON_ISSUE",
  "displayName": "쿠폰 문제",
  "description": "쿠폰이 사라졌거나 적용되지 않는 문제",
  "examples": [
    "쿠폰이 사라졌어요",
    "쿠폰 적용이 안 돼요",
    "받은 쿠폰 어디서 확인하나요?"
  ],
  "recommendedHandlingType": "RAG",
  "confidence": 0.88,
  "reason": "최근 2주간 쿠폰 관련 문의가 반복적으로 발생함"
}
```

---

## 12. Human-in-the-loop

Intent 자동 생성은 바로 운영 반영하지 않는다.

안전한 흐름:

```text
AI가 Intent 후보 생성
↓
Company Admin이 검토
↓
수정/병합/삭제
↓
승인된 Intent만 운영 반영
```

이유:

- 중복 Intent 생성 가능
- 너무 세부적인 Intent 생성 가능
- 회사 정책과 다르게 해석 가능
- 개인정보가 예시에 포함될 가능성

---

## 13. LangGraph 확장 구조

MVP에서는 단순 Chain으로 충분하다.  
추후 Agent 처리가 필요해지면 LangGraph를 사용한다.

예상 그래프:

```text
START
↓
classify_intent
↓
route_by_intent
├─ FAQ_QUESTION → rag_answer
├─ REFUND_POLICY → rag_answer
├─ REFUND_REQUEST → create_handoff
├─ DELIVERY_TRACKING → call_delivery_api
├─ PAYMENT_ISSUE → create_handoff
├─ HUMAN_HANDOFF → create_handoff
└─ UNKNOWN → ask_clarifying_question
↓
save_message
↓
END
```

---

## 14. Intent DB 구조

### intents

```text
id
company_id
name
display_name
description
handling_type
priority
active
created_at
updated_at
```

### intent_examples

```text
id
company_id
intent_id
example_text
created_at
```

### intent_classification_logs

```text
id
company_id
conversation_id
message_id
message
predicted_intent
confidence
reason
created_at
```

---

## 15. Intent 품질 평가

지표:

```text
분류 정확도
UNKNOWN 비율
상담원 수정률
상담원 전환율
자동응답 성공률
고객 불만족 비율
```

개선 대상:

```text
UNKNOWN으로 자주 분류되는 질문
상담원이 자주 수정하는 Intent
고객 불만족이 높은 Intent
```

---

## 16. 주의할 점

### 16.1 정책 질문과 실제 요청 구분

```text
"환불 가능해요?"
→ REFUND_POLICY

"환불해 주세요."
→ REFUND_REQUEST
```

### 16.2 배송 정책과 배송 조회 구분

```text
"배송은 보통 며칠 걸려요?"
→ FAQ_QUESTION 또는 DELIVERY_POLICY

"내 배송 어디까지 왔어요?"
→ DELIVERY_TRACKING
```

### 16.3 상담원 연결은 즉시 존중

고객이 직접 상담원 연결을 요청하면 AI가 계속 붙잡지 않는다.

---

## 17. 참고 자료

- LangGraph Overview: https://docs.langchain.com/oss/python/langgraph/overview
- LangChain Retrieval: https://docs.langchain.com/oss/python/langchain/retrieval
- OWASP LLM Top 10: https://owasp.org/www-project-top-10-for-large-language-model-applications/
