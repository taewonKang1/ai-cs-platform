# 07. MVP 범위 정의

## 1. MVP 목표

```text
쇼핑몰 웹챗에서 고객이 질문한다.
↓
개인정보가 마스킹된다.
↓
FAQ/RAG 기반으로 AI가 답변한다.
↓
답변이 어려우면 상담원에게 전환한다.
↓
상담원은 자동 요약을 보고 이어받는다.
↓
사용량은 CS Credit으로 차감된다.
```

---

## 2. MVP 포함 기능

| 기능 | 포함 여부 |
|---|---:|
| Tenant/API Key | O |
| Web Chat Widget | O |
| PII Shield | O |
| Conversation 저장 | O |
| Inquiry Triage Agent | O |
| RAG Answer Agent | O |
| Evidence Validation 기본형 | O |
| Handoff Summary | O |
| 관리자 상담 목록 | O |
| 문서 업로드 | O |
| Vector DB 인덱싱 | O |
| CS Credit 차감 | O |

---

## 3. MVP 제외 기능

| 기능 | 이유 |
|---|---|
| 카카오/네이버톡톡 | 채널 복잡도 높음 |
| 자동 보상 지급 | 승인/정책 필요 |
| 실제 환불 처리 | 법적/금전 리스크 |
| 자동 학습 반영 | 위험, 승인 필요 |
| 모델 선택 UI | 고객 혼란/원가 통제 어려움 |
| 코드 자동 개선 | 내부 전용 기능 |
| 완전 자율 Supervisor | 후순위 |

---

## 4. MVP 완료 기준

```text
1. 테스트 쇼핑몰 페이지에 웹챗을 삽입한다.
2. 고객이 메시지를 보내면 backend가 수신한다.
3. FastAPI PII가 개인정보를 마스킹한다.
4. masked_message가 저장된다.
5. Agent Runtime이 intent를 판단하고 RAG 답변을 생성한다.
6. AI 답변이 웹챗에 표시된다.
7. 상담원 전환 시 handoff summary가 생성된다.
8. 관리자 콘솔에서 상담 내역을 확인한다.
9. CS Credit이 차감된다.
```
