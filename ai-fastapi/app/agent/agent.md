1. CS Answer Agent
- 고객 질문 처리
- RAG 답변 생성
- 상담원 연결 판단

2. Intent Classification Agent
- 질문 의도 분류

3. Emotion Analysis Agent
- 고객 분노/불만/긴급도 수치화

4. Compensation Policy Agent
- 보상 단계 판단
- 적립금/쿠폰/상급 상담원 연결 판단

5. Knowledge Gap Agent
- 답변 불가 질문 저장
- 반복 질문 후보 생성

6. Admin Communication Agent
- 관리자에게 물어볼 질문 생성
- 지식 보강 요청 문장 생성

7. Admin Answer Structuring Agent
- 관리자 답변을 공개/내부/보상/금지 정보로 분리

8. Model Router Agent
- 조건부 LLM provider/model 선택

9. Retrieval Grader Agent
- RAG 검색 결과가 답변 가능한지 판단

10. Query Rewrite Agent
- RAG 검색 실패 시 질문 재작성

11. Grounding Check Agent
- 생성 답변이 문서 근거와 일치하는지 확인

12. Feature Review Agent
- 추가 개발 필요 기능 분석
- 서비스 개선점 제안

13. Code Repair Agent
- 에러 로그 분석
- 코드 수정안 생성
- 테스트 후 PR 생성

14. QA Evaluation Agent
- 답변 품질 평가
- 테스트 케이스 생성
- 회귀 테스트 관리

15. Cost Optimization Agent
- 모델 비용 추적
- 저비용 모델 전환 제안

반복 CS 문의를 자동 처리하고,
답변 불가 문의를 스스로 발견해 지식으로 전환하며,
고객 감정과 보상 필요성을 수치화하고,
고객사 승인 정책 안에서 응대/보상/상담원 연결을 판단하며,
운영 중 발생하는 기능 공백과 코드 오류까지 지속적으로 개선하는
자가 개선형 AI CS 운영 플랫폼