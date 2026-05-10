# 01. 시스템 아키텍처

## 1. 전체 구조

```text
[Customer Channel]
웹챗 / 이메일 / 네이버톡톡 / 카카오 상담톡
        ↓
[Spring Boot Backend]
Tenant / API Key / Feature / Billing / Conversation
        ↓
[FastAPI PII Shield]
개인정보 마스킹
        ↓
[Spring Boot Conversation Store]
raw 암호화 저장 / masked 저장
        ↓
[Python Agent Runtime]
Triage / RAG / Evidence / Handoff / Compensation
        ↓
[Tool Gateway]
주문조회 / 배송조회 / 환불 가능 여부 / 보상 정책
        ↓
[Response]
고객 응답 / 상담원 전환 / 승인 요청
        ↓
[Credit Settlement + Audit Log]
```

---

## 2. 실시간 경로

실시간 경로에 포함되는 작업:

1. API Key 검증
2. Credit Pre-Auth
3. PII 마스킹
4. 메시지 저장
5. Inquiry Triage
6. RAG 검색/답변
7. Evidence Validation
8. Handoff Summary 조건부 생성
9. 응답 전송
10. Credit Settlement

실시간 경로에서 제외할 작업:

- FAQ 후보 생성
- 자동 학습
- 대량 평가
- 비용 리포트
- 지식 중복 제거
- 문서 재색인 장기 작업

---

## 3. 비동기/배치 경로

```text
Event Queue
├─ answer.failed
├─ faq.candidate.created
├─ approval.approved
├─ credit.warning
├─ handoff.created
└─ document.uploaded
```

배치 작업:

- Knowledge Gap 분석
- FAQ 후보 생성
- 관리자 답변 구조화
- RAG 재색인
- Conversation Learning 후보 생성
- Offline QA Evaluation

---

## 4. 서비스별 책임

| 서비스 | 책임 |
|---|---|
| Spring Boot | 정책, 저장, 과금, 권한, 채널, 승인 |
| FastAPI PII | 개인정보 탐지·마스킹 |
| Python Agent Runtime | AI 판단과 생성 |
| Vector DB | 승인된 지식 검색 |
| Redis | 캐시, rate limit, event queue |
| PostgreSQL | 영속 데이터 저장 |
| Admin Frontend | 고객사 관리 UI |
| Widget Frontend | 고객 채팅 UI |

---

## 5. 장애 대응

| 장애 | 대응 |
|---|---|
| PII Shield 장애 | AI 호출 차단, handoff |
| Agent Runtime 장애 | 안전 템플릿 또는 handoff |
| LLM 장애 | fallback 또는 handoff |
| Vector DB 장애 | 정적 FAQ fallback |
| Billing 장애 | ledger pending 후 재처리 |
| Channel 장애 | retry queue |

---

## 6. 응답 시간 목표

| 문의 유형 | 목표 |
|---|---:|
| 단순 FAQ | 2~4초 |
| 일반 RAG | 3~6초 |
| 상담원 요청 | 2~5초 |
| 보상/불만 | 5~9초 |
| 고위험 문의 | 3~6초 |

접수 메시지는 0.3초 이내 표시한다.
