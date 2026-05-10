# frontend-admin/ — 고객사 관리자 콘솔 설계

## 1. 역할 정의

`frontend-admin/`은 고객사가 AI CS 플랫폼을 관리하는 웹 콘솔이다.

핵심 기능:

1. 상담 목록/상세 조회
2. AI 답변/근거 확인
3. 상담원 handoff 처리
4. FAQ/정책 문서 관리
5. FAQ 후보 승인/반려
6. Credit 사용량 확인
7. API Key/채널 관리
8. Agent 기능 ON/OFF
9. PII 정책 확인
10. 승인 요청 처리

---

## 2. 중요 설계 원칙

### 2.1 원본 개인정보는 기본적으로 숨긴다

상담 화면 기본값은 `masked_message`다.

원본 조회 조건:

1. 권한 필요
2. 조회 사유 입력
3. Audit Log 기록
4. 주민번호/카드번호 등 고위험 정보는 원본 표시 금지 또는 부분 표시

### 2.2 고객사에게 모델명은 보여주지 않는다

보여줄 것:

- CS Credit 사용량
- AI 응답 수
- 자동 해결률
- Handoff 수
- FAQ 부족 항목

보여주지 않을 것:

- OpenAI/Gemini/Claude/Groq 사용 여부
- 모델별 원가
- 내부 프롬프트
- fallback 정책

### 2.3 고객사 기능 설정은 필수/선택으로 분리한다

필수 기능은 끌 수 없다.

필수:

- PII Shield
- Basic Triage
- Handoff Summary
- Audit Log
- Billing Ledger

선택:

- 보상 판단
- Knowledge Growth
- 자동 학습 후보
- 네이버/카카오 연동
- 고급 분석 리포트

---

## 3. 폴더 구조

```text
frontend-admin/
├─ src/
│  ├─ app/
│  ├─ pages/
│  ├─ features/
│  ├─ components/
│  ├─ api/
│  ├─ types/
│  └─ styles/
├─ package.json
├─ vite.config.ts
└─ README.md
```

---

## 4. 주요 페이지

## 4.1 DashboardPage

목표:

- 오늘 문의 수
- AI 답변 수
- handoff 수
- 답변 실패 수
- Credit 사용량
- 상위 문의 유형

카드 예시:

| 카드 | 설명 |
|---|---|
| 오늘 문의 | 총 수신 메시지 |
| AI 자동응답 | AI가 응답한 건수 |
| 상담원 전환 | handoff 건수 |
| FAQ 부족 | Knowledge Gap 건수 |
| Credit 사용량 | 이번 달 사용량 |

---

## 4.2 ConversationsPage

상담 목록.

필터:

- 상태: OPEN / AI_PROCESSING / HANDOFF / CLOSED
- 채널: WEB_CHAT / EMAIL / NAVER / KAKAO
- 위험도: LOW / MEDIUM / HIGH
- 문의 유형
- 상담원 배정 여부

표시 컬럼:

- 상담 ID
- 고객 식별자
- 채널
- 마지막 메시지
- intent
- risk_level
- status
- created_at

---

## 4.3 ConversationDetailPage

상담 상세 화면.

기능:

- 메시지 타임라인
- AI 답변 근거 문서 표시
- Agent Route 표시
- Handoff Summary 표시
- 상담원 답변 작성
- 원본 보기 요청
- 내부 메모 작성

주의:

- 기본 메시지는 masked_message
- 원본 보기 클릭 시 권한 확인 + 사유 입력
- 원본 조회 이벤트는 audit log에 저장

---

## 4.4 KnowledgePage

FAQ/정책 문서 관리.

기능:

- 문서 업로드
- 문서 유형 선택
- 승인 상태 관리
- chunk/embedding 상태 확인
- 문서 버전 관리
- RAG 반영/제외

문서 유형:

- 배송 정책
- 교환 정책
- 반품 정책
- 환불 정책
- 상품 FAQ
- 보상 정책

---

## 4.5 FaqCandidatePage

Knowledge Gap에서 생성된 FAQ 후보 관리.

기능:

- 반복 질문 그룹 확인
- AI가 만든 FAQ 후보 보기
- 관리자 수정
- 승인/반려
- 승인 시 Knowledge Document 생성
- vector index 재색인 요청

중요:

- FAQ 후보는 자동 공개 금지
- 승인 후에만 RAG 반영

---

## 4.6 ApprovalPage

승인 대기 작업 관리.

승인 대상:

- FAQ 공개 반영
- 보상 지급
- 쿠폰/적립금 지급
- 환불 요청 생성
- 정책 변경
- 자동 학습 결과 반영

표시 항목:

- 요청 유형
- 요청 Agent
- 제안 내용
- 위험도
- 근거
- 승인/반려 버튼

---

## 4.7 BillingPage

CS Credit 사용량 확인.

표시:

- 요금제
- 포함 Credit
- 사용 Credit
- 잔여 Credit
- 초과 예상 금액
- 사용량 추이
- event별 사용량

고객에게 보여주지 않을 것:

- 실제 LLM token
- 모델별 원가
- vendor별 가격

---

## 4.8 AgentSettingsPage

Agent 기능 설정.

필수 기능은 disabled 상태로 표시.

예시:

| 기능 | 상태 | 변경 가능 |
|---|---|---|
| PII Shield | ON | 불가 |
| Basic Triage | ON | 불가 |
| RAG Answer | ON | 가능 |
| Handoff Summary | ON | 불가 |
| Compensation Agent | OFF | 가능 |
| Knowledge Growth | ON | 가능 |
| Auto Learning Candidate | OFF | 가능 |

---

## 4.9 PiiPolicyPage

PII 정책 관리.

기능:

- 원본 보관 기간
- 상담원 원본 조회 허용 여부
- 고객사 custom pattern 등록
- 주문번호 패턴 테스트
- 마스킹 통계 확인

주의:

- 개인정보 마스킹 자체는 OFF 불가

---

## 5. API 클라이언트 구조

```text
api/
├─ httpClient.ts
├─ authApi.ts
├─ conversationApi.ts
├─ knowledgeApi.ts
├─ billingApi.ts
├─ channelApi.ts
├─ agentApi.ts
├─ approvalApi.ts
└─ piiApi.ts
```

---

## 6. 권한 설계

역할:

| Role | 권한 |
|---|---|
| OWNER | 모든 설정/결제/승인 |
| ADMIN | 상담/문서/승인 관리 |
| AGENT | 상담 처리 |
| VIEWER | 조회만 가능 |
| BILLING_MANAGER | 사용량/결제 관리 |

원본 개인정보 조회는 OWNER/ADMIN 중 별도 권한이 있는 사용자만 가능.

---

## 7. MVP 개발 우선순위

1. 로그인/기본 레이아웃
2. 대시보드
3. 상담 목록
4. 상담 상세
5. 문서 업로드
6. Credit 사용량
7. API Key 관리
8. Handoff Queue
9. FAQ 후보 승인
10. Agent 설정
11. PII 정책

---

## 8. 완료 기준

MVP 완료 기준:

```text
1. 고객사가 상담 목록을 볼 수 있다.
2. 상담 상세에서 메시지와 AI 답변을 확인할 수 있다.
3. handoff된 상담을 상담원이 이어받을 수 있다.
4. FAQ/정책 문서를 업로드할 수 있다.
5. CS Credit 사용량을 확인할 수 있다.
6. API Key를 발급/중지할 수 있다.
7. 개인정보 원본 조회는 권한과 감사 로그를 거친다.
```
