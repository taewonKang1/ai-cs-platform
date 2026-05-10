# 06. Agent 설계

## 1. 최종 Agent 구조

실시간 Agent:

1. Main Agent
2. Inquiry Triage Agent
3. RAG Answer Agent
4. Evidence Validation Agent
5. Handoff Agent
6. Handoff Summary Agent
7. Compensation Policy Agent 조건부
8. Response Formatter Agent

배치 Agent:

1. Knowledge Gap Agent
2. FAQ Candidate Agent
3. Admin Answer Structuring Agent
4. Duplicate Knowledge Agent
5. Offline QA Evaluation Agent
6. Conversation Learning Agent
7. Autonomous Supervisor

고객사 비노출 내부 Agent:

1. Incident Detection Agent
2. Code Repair Assistant
3. PR Draft Agent
4. Deployment Guard

---

## 2. Inquiry Triage Agent

역할:

- intent 분류
- emotion 분석
- risk 판단
- priority 판단
- handoff 필요 여부
- rag 필요 여부
- 보상 판단 필요 여부
- agent route 결정

출력 schema:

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

---

## 3. RAG Answer Agent

역할:

- 고객 질문에 맞는 문서 검색
- 문서 기반 답변 생성
- 사용 근거 반환

답변 금지 상황:

- 근거 문서 없음
- 문서끼리 충돌
- 정책 버전 오래됨
- 법적/개인정보 고위험
- 보상/환불 조건 불명확

---

## 4. Evidence Validation Agent

역할:

- 답변이 근거에 있는지 검증
- 정책 위반 표현 차단
- 과도한 약속 차단

금지 표현 예:

```text
무조건 환불됩니다.
저희 책임입니다.
반드시 보상됩니다.
확실히 처리됩니다.
```

---

## 5. Handoff Summary Agent

상담원에게 넘길 요약을 생성한다.

필수 출력:

```json
{
  "summary": "고객은 배송 지연으로 불만을 제기했습니다.",
  "intent": "DELIVERY_DELAY",
  "risk_level": "MEDIUM",
  "emotion_level": "HIGH",
  "previous_actions": ["배송 정책 안내"],
  "recommended_action": "주문 상태 확인 후 예상 도착일 안내"
}
```

---

## 6. Compensation Policy Agent

역할:

- 보상 가능성 추천
- 필요한 승인 여부 판단
- 금액/정책 근거 제시

실제 지급은 하지 않는다.

---

## 7. Conversation Learning Agent

실시간 제외.

역할:

- 상담이력에서 좋은 답변 후보 추출
- 나쁜 답변 감지
- FAQ 후보 생성
- 평가 데이터셋 생성

반영 방식:

```text
후보 생성 → 관리자 승인 → RAG/템플릿 반영
```

---

## 8. Autonomous Supervisor

역할:

- SLA 감시
- 답변 실패 증가 감시
- FAQ 부족 감시
- Credit 사용량 감시
- 품질 리포트 생성

고객사에게 내부 장애/코드 관련 정보는 노출하지 않는다.

---

## 9. Agent 실행 원칙

```text
1. 모든 Agent를 매번 실행하지 않는다.
2. Triage 결과로 필요한 Agent만 실행한다.
3. 비활성 feature는 실행하지 않는다.
4. write action은 Tool Gateway/Approval을 거친다.
5. Agent output은 항상 schema validation한다.
6. high risk 문의는 AI 단독 답변을 제한한다.
```
