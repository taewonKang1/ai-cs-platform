# Credit Usage Billing

## 목적

AI CS Platform의 credit은 tenant별 선불/할당 사용량을 추적하기 위한 내부 미터링 단위다. 메시지 처리마다 `credit_ledger`에 사용 이벤트를 남기고, `tenant_credit_balance`를 즉시 갱신해 admin 화면에서 실시간에 가깝게 확인할 수 있게 한다.

## 참고한 공개 문서

- Stripe Usage-based billing: meter event는 사용량 기록 단위이며, 중복 기록 방지를 위해 idempotency key를 사용할 수 있다.  
  https://docs.stripe.com/billing/subscriptions/usage-based/how-it-works
- Stripe usage recording API: usage event 전송 시 재시도/지연으로 같은 사용량이 중복 기록되지 않도록 idempotency key를 사용하라고 안내한다.  
  https://docs.stripe.com/billing/subscriptions/usage-based/recording-usage-api
- AWS API Gateway usage/throttling: API 사용량을 plan, quota, throttle로 제한/관리하는 방식을 제공한다.  
  https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-request-throttling.html

## 현재 구현 방식

외부 결제사로 바로 전송하지 않고, 내부 DB를 authoritative usage ledger로 사용한다.

1. `/api/v1/messages/ingest`가 고객 메시지를 처리한다.
2. 고객 메시지 저장, PII 처리, AI 답변 또는 상담원 전환 응답이 결정된다.
3. `BillingService.chargeMessageUsage(...)`가 credit 비용을 계산한다.
4. `credit_ledger`에 `SETTLED` 이벤트를 저장한다.
5. `tenant_credit_balance.used_credits`와 `remaining_credits`를 즉시 갱신한다.
6. admin Dashboard/Billing 화면은 3초마다 balance와 ledger를 다시 조회한다.

## 과금 단위

현재 MVP 과금 공식:

```text
credit =
  1.00  기본 메시지 처리
+ 2.00  AI 답변 생성 시
  또는 0.50 상담원 대기/안전 handoff 시
+ 0.10  탐지된 PII entity 1개당
+ 0.25  고객 메시지 + 응답 텍스트 1,000자 블록당
```

계산 결과는 소수점 둘째 자리로 반올림한다.

## 이벤트 타입

- `MESSAGE_INGEST_AI`: 고객 메시지에 AI 답변이 생성된 경우
- `MESSAGE_INGEST_AI_HANDOFF`: AI 처리 후 handoff가 필요한 경우
- `MESSAGE_INGEST_HUMAN_PENDING`: 이미 상담원 전환된 대화에 고객 메시지가 추가된 경우
- `MESSAGE_INGEST_SAFE_HANDOFF`: PII 실패/보호 정책으로 안전 handoff 처리된 경우

## 잔액 정책

- tenant balance가 없으면 개발 편의상 `aics.billing.default-plan-id`, `aics.billing.default-included-credits` 기준으로 자동 생성한다.
- 사용량은 실시간으로 누적된다.
- remaining credit이 0 이하가 되면 상태는 `EXHAUSTED`가 된다.
- 총 사용률이 90% 이상이면 `WARNING`, 그 외에는 `ACTIVE`다.
- 현재 MVP는 hard stop이 아니라 overage 기록을 허용한다. 운영 hard cap이 필요하면 message ingest 초기에 pre-auth를 강제하고 부족 시 402/429 계열 응답으로 차단해야 한다.

## Admin 확인

- Dashboard의 Credit 사용률 KPI는 `tenant_credit_balance`에서 계산한다.
- Billing 화면은 3초마다 다음 endpoint를 polling한다.
  - `GET /api/v1/billing/credits/{tenantId}`
  - `GET /api/v1/billing/ledger/{tenantId}`
- ledger가 없으면 mock 이벤트를 보여주지 않고 빈 상태를 표시한다.

## 향후 보강

- `credit_ledger`에 idempotency key 컬럼 추가
- message ingest trace id 또는 message id 기반 중복 과금 방지
- pre-auth/reserve/settle 2단계 과금
- hard cap 정책과 overage 허용 정책 tenant별 분리
- Stripe/Lago 등 외부 billing provider에는 내부 ledger를 기준으로 batch sync
