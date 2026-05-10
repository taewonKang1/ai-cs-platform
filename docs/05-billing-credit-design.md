# 05. CS Credit 과금 설계

## 1. 과금 원칙

고객에게 외부 LLM 토큰을 판매하지 않는다.

고객-facing:

```text
CS Credit
```

내부-facing:

```text
LLM token + retrieval + tool call + channel fee + storage + cache cost
```

---

## 2. 과금 구조

```text
월 기본료
+ 포함 CS Credit
+ 초과 CS Credit
+ 채널 발송비
+ 저장공간/로그 보관비
+ 상담원 좌석비
+ 외부 시스템 연동비
+ 고급 기능 Add-on
```

---

## 3. Credit 차감 기준 MVP

| 작업 | Credit |
|---|---:|
| 단순 FAQ 답변 | 1 |
| 일반 RAG 답변 | 2 |
| 주문/배송 조회 포함 | 2~3 |
| Handoff Summary | 1 |
| 보상 판단 | 3 |
| FAQ 후보 생성 | batch credit |
| 자동 학습 후보 | batch credit |

---

## 4. Credit 처리 흐름

```text
1. 메시지 수신
2. 예상 경로 기반 Credit Pre-Auth
3. PII Shield
4. Agent Runtime
5. 응답 생성
6. 실제 사용량 Settlement
7. Ledger 기록
8. 잔액 부족 시 API Key/Channel 상태 변경
```

---

## 5. 초과 사용 정책

| 사용량 | 상태 | 처리 |
|---:|---|---|
| 70% | NOTICE | 관리자 알림 |
| 90% | WARNING | 저비용 라우팅, 알림 |
| 100% | EXHAUSTED | 신규 AI intake 차단 |
| Auto Recharge ON | ACTIVE | 자동 충전 후 계속 사용 |

최종 고객에게는 과금 문제를 직접 노출하지 않는다.

표시 예시:

```text
현재 상담원에게 연결해드릴게요.
```

---

## 6. 요금제 예시

| 플랜 | 대상 | 포함 기능 |
|---|---|---|
| Free | 체험 | 웹챗, 기본 FAQ, 제한 Credit |
| Starter | 소형몰 | PII, RAG, handoff summary |
| Pro | 성장몰 | Knowledge Gap, FAQ 후보, 네이버/카카오 옵션 |
| Business | CS팀 운영 | 보상 판단, 자동 학습 후보, 고급 리포트 |
| Enterprise | 대형 고객 | 전용 DB, SSO, SLA, 커스텀 연동 |

---

## 7. 모델 선택 정책

고객사에게 모델을 선택하게 하지 않는다.

내부 Model Router:

| 상황 | 모델 tier |
|---|---|
| 단순 FAQ | fast_low_cost |
| 일반 RAG | balanced |
| 보상/정책 | premium_reasoning |
| 자동학습/평가 | batch_low_cost |
| 고위험 법적/개인정보 | AI 답변 제한 + handoff |

---

## 8. 고객에게 보여줄 지표

보여줄 것:

- 이번 달 사용 Credit
- 잔여 Credit
- 예상 초과 비용
- 문의 수
- AI 자동응답 수
- handoff 수
- FAQ 부족 수

보여주지 않을 것:

- 실제 input/output token
- 모델명
- vendor별 원가
- prompt 내용

---

## 9. 완료 기준

```text
1. 메시지 1건마다 Credit이 예약/정산된다.
2. credit_ledger에 모든 사용 내역이 저장된다.
3. 관리자 콘솔에서 사용량을 확인할 수 있다.
4. Credit 소진 시 API Key/channel을 중지할 수 있다.
5. 고객에게 모델명과 실제 토큰 원가는 노출되지 않는다.
```
