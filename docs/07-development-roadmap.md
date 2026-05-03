# 07. Development Roadmap

## 1. 문서 목적

이 문서는 `AI CS Platform`의 개발 순서와 단계별 목표를 정의한다.  
바이브 코딩/AI 코딩 도구를 활용하더라도 구조가 무너지지 않도록, 기능을 작은 단위로 나누어 개발한다.

---

## 2. 전체 개발 전략

핵심 원칙:

```text
1. AI/RAG 핵심부터 검증한다.
2. Spring Boot로 서비스 백엔드를 붙인다.
3. 관리자 페이지와 위젯을 붙인다.
4. company_id 기반 멀티테넌트를 강화한다.
5. 외부 채널과 요금제는 MVP 이후로 미룬다.
```

처음부터 모든 기능을 만들지 않는다.

---

## 3. Phase 0: 프로젝트 세팅

목표:

```text
루트 폴더 생성
Git 초기화
기본 폴더 구조 생성
README와 docs 작성
```

작업:

```bash
mkdir ai-cs-platform
cd ai-cs-platform

mkdir backend-spring
mkdir ai-fastapi
mkdir frontend-admin
mkdir frontend-widget
mkdir infra
mkdir docs
mkdir prompts

git init
```

완료 기준:

```text
폴더 구조 생성 완료
README.md 생성
docs 8개 문서 생성
Git 초기화 완료
```

---

## 4. Phase 1: FastAPI RAG MVP

목표:

```text
문서를 업로드하고 질문하면 AI가 문서 기반으로 답변한다.
```

작업 순서:

```text
1. ai-fastapi 프로젝트 생성
2. FastAPI main.py 구성
3. /health API 생성
4. 문서 업로드 API 생성
5. PDF/TXT 텍스트 추출
6. chunking 구현
7. embedding 생성
8. Chroma 저장
9. /rag/ask API 생성
10. LLM 답변 생성
11. sources 반환
```

우선 API:

```text
GET  /api/ai/health
POST /api/ai/documents/index
POST /api/ai/rag/ask
POST /api/ai/intent/classify
```

완료 기준:

```text
로컬 문서 1개 업로드
질문 3개 테스트
문서 기반 답변 성공
출처 chunk 반환
```

주의:

```text
company_id metadata를 처음부터 넣는다.
```

---

## 5. Phase 2: Spring Boot Backend MVP

목표:

```text
회사, 사용자, 상담방, 메시지, 문서 메타데이터를 관리한다.
```

작업 순서:

```text
1. Spring Boot 프로젝트 생성
2. PostgreSQL 연결
3. 공통 응답 포맷 생성
4. 예외 처리 구조 생성
5. Company Entity 생성
6. User Entity 생성
7. JWT 로그인 구현
8. Conversation Entity 생성
9. Message Entity 생성
10. Document Entity 생성
11. FastAPI Client 구현
12. /api/ai-proxy/ask 구현
```

우선 API:

```text
POST /api/auth/signup
POST /api/auth/login
GET  /api/companies/me
POST /api/conversations
GET  /api/conversations
GET  /api/conversations/{id}
GET  /api/conversations/{id}/messages
POST /api/conversations/{id}/messages
POST /api/documents/upload
POST /api/ai-proxy/ask
```

완료 기준:

```text
회원가입 가능
로그인 가능
상담방 생성 가능
메시지 저장 가능
FastAPI RAG 호출 가능
```

주의:

```text
모든 조회는 company_id 조건을 포함한다.
```

---

## 6. Phase 3: Frontend Admin MVP

목표:

```text
관리자가 로그인하고 상담/문서를 관리할 수 있다.
```

작업 순서:

```text
1. Vite + React + TypeScript 프로젝트 생성
2. Axios client 설정
3. 로그인 페이지
4. 레이아웃 구성
5. 대시보드 페이지
6. 상담 목록 페이지
7. 상담 상세 페이지
8. 메시지 목록/입력 UI
9. 문서 업로드 페이지
10. AI 답변 추천 표시
```

페이지:

```text
/login
/dashboard
/conversations
/conversations/:id
/documents
/settings
```

완료 기준:

```text
로그인 후 상담 목록 조회
상담 상세에서 메시지 확인
문서 업로드 가능
AI 답변 확인 가능
```

---

## 7. Phase 4: Frontend Widget MVP

목표:

```text
고객사 사이트에 삽입 가능한 채팅 위젯을 만든다.
```

작업 순서:

```text
1. Vite 프로젝트 생성
2. Widget 컴포넌트 작성
3. 채팅 버튼 UI
4. 채팅창 UI
5. 메시지 입력
6. /api/widget/conversations 호출
7. /api/widget/messages 호출
8. conversationId localStorage 저장
9. widget build 설정
10. 테스트 HTML에 삽입
```

삽입 예:

```html
<script 
  src="./widget.js"
  data-company-id="1"
  data-widget-key="abc123">
</script>
```

완료 기준:

```text
테스트 HTML에서 위젯 표시
메시지 전송 가능
AI 답변 표시
conversationId 유지
```

---

## 8. Phase 5: 통합 MVP

목표:

```text
Widget → Spring Boot → FastAPI → Spring Boot → Widget 흐름 완성
```

통합 흐름:

```text
고객 질문
↓
Widget
↓
Spring Boot 메시지 저장
↓
FastAPI RAG 호출
↓
AI 답변 생성
↓
Spring Boot AI 메시지 저장
↓
Widget에 응답
↓
Admin에서 상담 이력 확인
```

완료 기준:

```text
고객 위젯에서 질문
AI 답변 반환
관리자 화면에서 대화 확인
문서 기반 답변 확인
```

---

## 9. Phase 6: 멀티테넌트 강화

목표:

```text
고객사별 데이터가 안전하게 분리된다.
```

작업:

```text
1. 모든 Entity에 company_id 점검
2. 모든 Repository query에 company_id 조건 추가
3. 모든 Controller/Service 권한 검증
4. Vector Store 검색 시 company_id filter 강제
5. 테스트 데이터 A/B 회사 생성
6. 교차 접근 테스트 작성
```

테스트:

```text
A 회사 사용자가 B 회사 conversation 조회 시 실패
A 회사 질문에 B 회사 문서가 검색되지 않음
A 회사 widgetKey로 B 회사 접근 불가
```

완료 기준:

```text
교차 접근 테스트 통과
company_id 없는 핵심 API 없음
```

---

## 10. Phase 7: Intent 고도화

목표:

```text
질문 유형에 따라 RAG/상담원 연결/고정 답변을 분기한다.
```

작업:

```text
1. 기본 Intent seed 생성
2. FastAPI intent classify API 구현
3. Spring Boot에서 intent 결과 저장
4. intent별 handling_type 적용
5. HUMAN_HANDOFF 자동 전환
6. 관리자 화면에서 intent 표시
```

완료 기준:

```text
환불 정책 문의 → RAG
환불 요청 → 상담원 연결
상담원 연결 요청 → WAITING_AGENT
UNKNOWN → 재질문 또는 상담원 연결
```

---

## 11. Phase 8: Redis 추가

목표:

```text
캐시, rate limit, 임시 상태 저장을 지원한다.
```

작업:

```text
1. Redis docker-compose 추가
2. Spring Boot Redis 설정
3. widget rate limit
4. AI 답변 캐시 실험
5. conversation 임시 상태 저장
```

완료 기준:

```text
동일 IP/위젯 과도 요청 제한
Redis 연결 확인
```

---

## 12. Phase 9: SSE Streaming

목표:

```text
AI 답변을 생성되는 대로 고객 화면에 표시한다.
```

작업:

```text
1. FastAPI streaming response 구현
2. Spring Boot SSE endpoint 구현
3. Widget EventSource 연결
4. token 단위 출력
5. done 이벤트 처리
```

완료 기준:

```text
답변이 한 번에 뜨지 않고 실시간으로 출력됨
```

---

## 13. Phase 10: pgvector 전환

목표:

```text
Chroma에서 PostgreSQL + pgvector로 전환 가능하게 만든다.
```

작업:

```text
1. pgvector extension 추가
2. document_embeddings 테이블 생성
3. embedding 저장 구현
4. cosine similarity 검색 구현
5. company_id filter 적용
6. Chroma/pgvector 선택 가능하게 abstraction
```

완료 기준:

```text
pgvector로 RAG 답변 가능
company_id filter 적용
```

---

## 14. Phase 11: Qdrant 확장

목표:

```text
고성능 벡터 검색과 payload filtering을 지원한다.
```

작업:

```text
1. Qdrant docker-compose 추가
2. collection 생성
3. payload schema 정의
4. upsert 구현
5. company_id filtering 구현
6. 검색 결과 비교
```

완료 기준:

```text
Qdrant 기반 검색 가능
payload company_id filter 적용
```

---

## 15. Phase 12: LangGraph Agent

목표:

```text
Intent에 따라 처리 흐름을 그래프로 분기한다.
```

작업:

```text
1. classify_intent node
2. route_by_intent node
3. rag_answer node
4. human_handoff node
5. static_response node
6. save_result node
7. checkpoint 적용 검토
```

완료 기준:

```text
FAQ는 RAG
환불 요청은 상담원 연결
상담원 요청은 즉시 handoff
```

---

## 16. Phase 13: 외부 채널 연동

우선순위:

```text
1. 카카오톡 챗봇 스킬
2. 카카오 상담톡
3. 이메일
4. 네이버톡톡
5. 인스타 DM
```

공통 구조:

```text
External Channel
↓
Channel Adapter
↓
Unified Conversation API
↓
AI/RAG
↓
Response Adapter
```

완료 기준:

```text
외부 채널 메시지가 conversations/messages에 통합 저장됨
```

---

## 17. Phase 14: 수익화/운영

목표:

```text
고객사별 사용량 기반 과금 가능 구조를 만든다.
```

작업:

```text
1. usage_logs 기록
2. 메시지 수 집계
3. AI 호출 수 집계
4. token 사용량 집계
5. 요금제 제한
6. 관리자 billing 화면
```

요금제 예:

```text
Basic
- 웹 채팅
- 월 1,000 AI 답변

Pro
- 웹 채팅 + 카카오 챗봇
- 월 10,000 AI 답변
- Intent 분석

Enterprise
- 커스텀 연동
- 상담톡/CRM/ERP
- SLA
```

---

## 18. 추천 작업 순서 요약

가장 먼저 할 것:

```text
1. ai-fastapi RAG
2. backend-spring 기본 API
3. frontend-admin
4. frontend-widget
5. 통합 테스트
```

나중에 할 것:

```text
Redis
SSE
pgvector
Qdrant
LangGraph
카카오톡
결제
```

---

## 19. 바이브 코딩 사용 전략

AI에게 한 번에 전체 프로젝트를 만들게 하지 않는다.

좋은 프롬프트 단위:

```text
1. FastAPI RAG 서버만 만들어줘
2. Spring Boot Conversation API만 만들어줘
3. React 상담 목록 화면만 만들어줘
4. Widget 메시지 전송 기능만 만들어줘
5. company_id 검증 리팩토링해줘
```

각 단계 완료 후:

```text
실행
테스트
오류 수정
리팩토링
다음 단계
```

---

## 20. 완료 기준: MVP v1

MVP v1은 다음이 되면 완료다.

```text
1. 고객사가 문서를 업로드한다.
2. 문서가 RAG 검색 가능 상태가 된다.
3. 고객이 위젯에서 질문한다.
4. AI가 문서 기반으로 답변한다.
5. 상담 이력이 저장된다.
6. 관리자가 상담 내역을 볼 수 있다.
7. 회사별 데이터가 분리된다.
```

---

## 21. 참고 자료

- Spring Boot: https://spring.io/projects/spring-boot
- React Versions: https://react.dev/versions
- FastAPI: https://fastapi.tiangolo.com/
- LangChain Retrieval: https://docs.langchain.com/oss/python/langchain/retrieval
- LangGraph: https://docs.langchain.com/oss/python/langgraph/overview
- pgvector: https://github.com/pgvector/pgvector
- Qdrant: https://qdrant.tech/documentation/
- Redis Rate Limiting: https://redis.io/docs/latest/develop/use-cases/rate-limiter/
