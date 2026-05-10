# 개발 로드맵

## Phase 0. 설계 확정

산출물:

- 대상 고객 정의
- MVP 범위 정의
- 아키텍처 문서
- API 계약 초안
- DB 설계 초안

완료 기준:

```text
팀원이 문서만 보고 어떤 서비스를 만드는지 이해할 수 있다.
```

---

## Phase 1. 프로젝트 기반 구축

작업:

1. 모노레포 생성
2. backend Spring Boot 생성
3. pii-service FastAPI 생성
4. agent-runtime FastAPI 생성
5. frontend-admin 생성
6. frontend-widget 생성
7. docker-compose local 구성
8. PostgreSQL/Redis/Vector DB 연결

완료 기준:

```text
docker-compose up으로 핵심 서비스가 실행된다.
```

---

## Phase 2. Spring Boot Control Plane

작업:

1. Tenant
2. API Key
3. Conversation
4. Message
5. Feature Gate
6. 기본 Audit Log

완료 기준:

```text
API Key로 tenant를 식별하고 메시지를 저장할 수 있다.
```

---

## Phase 3. FastAPI PII Shield

작업:

1. `/pii/mask`
2. phone/email/rrn/card/order_id recognizer
3. mask token 생성
4. backend 연동
5. raw 암호화 저장

완료 기준:

```text
Agent/LLM에는 masked_message만 전달된다.
```

---

## Phase 4. Agent Runtime MVP

작업:

1. `/agent/execute`
2. Inquiry Triage Agent
3. RAG Answer Agent 임시
4. Handoff Summary Agent
5. backend 연동

완료 기준:

```text
고객 메시지에 대해 AI 답변 또는 handoff 판단을 반환한다.
```

---

## Phase 5. RAG Knowledge Base

작업:

1. 문서 업로드
2. chunking
3. embedding
4. vector 저장
5. RAG 검색
6. 답변 근거 반환

완료 기준:

```text
FAQ/정책 문서 기반으로 답변한다.
```

---

## Phase 6. Web Chat Widget

작업:

1. Chat UI
2. 메시지 전송
3. AI 답변 표시
4. typing indicator
5. handoff notice

완료 기준:

```text
테스트 HTML에서 웹챗이 정상 동작한다.
```

---

## Phase 7. Admin Console MVP

작업:

1. 상담 목록
2. 상담 상세
3. 문서 관리
4. 사용량 관리
5. API Key 관리

완료 기준:

```text
고객사가 상담과 문서를 관리할 수 있다.
```

---

## Phase 8. CS Credit Billing

작업:

1. Credit Pre-Auth
2. Credit Settlement
3. Credit Ledger
4. 잔액 관리
5. API Key Suspend

완료 기준:

```text
메시지 처리 후 CS Credit이 차감된다.
```

---

## Phase 9. Handoff 완성

작업:

1. handoff 상태
2. 상담원 queue
3. handoff summary
4. 상담원 답변
5. AI 자동답변 중지

완료 기준:

```text
상담원이 요약을 보고 고객 문의를 이어받을 수 있다.
```

---

## Phase 10. Knowledge Gap / FAQ Growth

작업:

1. 답변 실패 저장
2. 유사 질문 그룹화
3. FAQ 후보 생성
4. 관리자 승인
5. RAG 재색인

완료 기준:

```text
답변 불가 문의가 승인 후 FAQ가 된다.
```

---

## Phase 11. 쇼핑몰 Tool

작업:

1. 주문조회
2. 배송조회
3. 환불 가능 여부
4. 교환 가능 여부
5. 보상 정책 조회

완료 기준:

```text
주문번호 기반으로 배송/주문 상태를 답변에 반영한다.
```

---

## Phase 12. 채널 확장

작업:

1. 이메일
2. 네이버톡톡
3. 카카오 상담톡
4. 인스타 DM

완료 기준:

```text
웹챗 외부 채널도 동일 파이프라인으로 처리한다.
```

---

## Phase 13. Conversation Learning

작업:

1. 상담이력 요약
2. 좋은 답변 후보
3. 나쁜 답변 탐지
4. 평가 데이터셋 생성
5. 관리자 승인 기반 반영

완료 기준:

```text
상담이력을 기반으로 개선 후보를 만들 수 있다.
```

---

## Phase 14. Autonomous Supervisor

작업:

1. SLA 감시
2. FAQ 부족 감시
3. 답변 실패 감시
4. 비용 감시
5. 품질 리포트

완료 기준:

```text
백그라운드에서 운영 상태를 감시하고 개선 제안을 생성한다.
```

---

## Phase 15. 상용화

작업:

1. HTTPS
2. Secret 관리
3. 모니터링
4. 백업
5. 이용약관/개인정보처리방침
6. 장애 대응 매뉴얼
7. 베타 고객 적용

완료 기준:

```text
실제 고객 쇼핑몰에 베타 적용할 수 있다.
```
