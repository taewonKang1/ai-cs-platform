# AI CS Platform

AI CS Platform은 웹 기반 고객지원 자동화 서비스입니다.  
고객사의 FAQ, 정책 문서, 상담 기록, 상품 설명서 등을 기반으로 AI가 고객 질문에 답변하고, 상담 이력을 통합 관리할 수 있도록 설계합니다.

최종 목표는 단순 챗봇이 아니라 **B2B용 AI CS SaaS 플랫폼**입니다.

---

## 1. 프로젝트 목표

이 프로젝트의 목표는 다음과 같습니다.

- 고객사별 AI 고객지원 챗봇 제공
- PDF/FAQ/문서 기반 RAG 답변 생성
- 회사별 데이터 분리
- 웹 채팅 위젯 제공
- 관리자 상담 대시보드 제공
- 상담 이력 저장 및 관리
- Intent 분류 기반 문의 유형 분석
- 추후 카카오톡, 이메일, 네이버톡톡 등 외부 채널 연동
- 추후 요금제/결제 기반 SaaS 서비스화

---

## 2. 전체 시스템 구조

```text
AI CS Platform
│
├─ 고객용 채팅 위젯
│   └─ 고객사 홈페이지에 삽입되는 채팅창
│
├─ 관리자 웹
│   └─ 상담 목록, 문서 업로드, AI 답변 확인
│
├─ Spring Boot 메인 백엔드
│   └─ 회원, 회사, 상담, 메시지, 문서, 권한 관리
│
├─ FastAPI AI 서버
│   └─ RAG, 임베딩, 벡터DB 검색, Intent 분류
│
├─ 일반 DB
│   └─ 회사, 사용자, 상담방, 메시지, 문서 메타데이터 저장
│
└─ Vector DB
    └─ 임베딩된 문서 저장 및 유사도 검색
```

---

## 3. 기술 스택

### Frontend

- React
- TypeScript
- Vite
- Axios
- React Query
- Zustand 또는 Context API
- Tailwind CSS 또는 MUI

### Backend

- Java 17
- Spring Boot 3.x
- Spring Security
- JPA / Hibernate
- MariaDB 또는 PostgreSQL
- JWT 인증

### AI Server

- Python
- FastAPI
- LangChain
- Chroma 또는 Qdrant
- HuggingFace Embeddings
- OpenAI / Gemini / Groq 등 LLM API

### Infra

- Docker
- Docker Compose
- GitHub
- 추후 AWS / GCP / Render / Railway / Fly.io 등 배포 가능

---

## 4. 폴더 구조

```text
ai-cs-platform/
│
├─ backend-spring/          # Spring Boot 메인 백엔드
│
├─ ai-fastapi/              # Python FastAPI AI/RAG 서버
│
├─ frontend-admin/          # 고객사 관리자 페이지
│
├─ frontend-widget/         # 고객사 사이트에 삽입할 채팅 위젯
│
├─ infra/                   # Docker, DB, 배포 설정
│
├─ docs/                    # 기획서, API 문서, DB 설계
│
├─ prompts/                 # Codex/Vibe 코딩용 프롬프트
│
├─ .gitignore
└─ README.md
```

---

## 5. 각 폴더 역할

### `backend-spring`

Spring Boot 기반 메인 서버입니다.

담당 기능:

- 회원가입 / 로그인
- JWT 인증
- 회사 관리
- 관리자 / 상담원 권한 관리
- 상담방 관리
- 메시지 저장
- 문서 메타데이터 관리
- FastAPI AI 서버 호출
- 웹 채팅 채널 연동
- 추후 카카오톡 / 이메일 / 외부 채널 연동

---

### `ai-fastapi`

Python FastAPI 기반 AI 서버입니다.

담당 기능:

- 문서 업로드 처리
- PDF / TXT / FAQ 문서 파싱
- 문서 Chunk 분할
- 임베딩 생성
- Vector DB 저장
- RAG 검색
- AI 답변 생성
- Intent 분류
- 상담 기록 기반 Intent 후보 생성

---

### `frontend-admin`

고객사 관리자 및 상담원용 웹 페이지입니다.

담당 기능:

- 로그인
- 대시보드
- 상담 목록 조회
- 상담 상세 조회
- AI 추천 답변 확인
- 문서 업로드
- 회사 설정
- 채팅 위젯 코드 확인

---

### `frontend-widget`

고객사 홈페이지에 붙이는 채팅 위젯입니다.

담당 기능:

- 채팅 버튼 표시
- 채팅창 열기 / 닫기
- 고객 메시지 전송
- AI 답변 표시
- `companyId` 기반 고객사 식별
- 상담방 유지

---

### `infra`

개발 및 배포 환경 설정 폴더입니다.

담당 기능:

- Docker Compose
- DB 설정
- Vector DB 설정
- 환경변수 예시
- 배포 스크립트

---

### `docs`

프로젝트 문서 폴더입니다.

예상 문서:

```text
docs/
├─ 00-overview.md
├─ 01-requirements.md
├─ 02-architecture.md
├─ 03-database-design.md
├─ 04-api-spec.md
├─ 05-rag-design.md
├─ 06-intent-design.md
└─ 07-development-roadmap.md
```

---

### `prompts`

바이브 코딩 / Codex / Cursor / ChatGPT 작업 프롬프트 저장 폴더입니다.

예상 문서:

```text
prompts/
├─ 01-ai-fastapi-rag.md
├─ 02-spring-boot-backend.md
├─ 03-react-admin.md
├─ 04-chat-widget.md
├─ 05-integration.md
└─ 06-refactoring.md
```

---

## 6. MVP 범위

초기 MVP에서는 다음 기능만 구현합니다.

### AI Server

- 문서 업로드
- 문서 Chunk 분리
- 임베딩 생성
- Chroma 저장
- 사용자 질문에 대한 RAG 답변 생성
- Intent 간단 분류

### Spring Boot Backend

- 회사 생성
- 사용자 생성
- 상담방 생성
- 메시지 저장
- 문서 메타데이터 저장
- FastAPI AI 서버 호출

### Admin Frontend

- 로그인
- 상담 목록
- 상담 상세
- 문서 업로드
- AI 답변 확인

### Widget Frontend

- 채팅 버튼
- 채팅창
- 메시지 입력
- AI 답변 출력

---

## 7. 초기에는 제외할 기능

초기 MVP에서는 다음 기능을 제외합니다.

- 카카오톡 상담톡 연동
- 결제 / 요금제
- 복잡한 권한 시스템
- CRM / ERP 연동
- 쇼핑몰 주문 DB 연동
- 고급 Agent 기능
- 상담원 자동 배정
- 멀티 채널 통합 Inbox
- 운영 모니터링
- 관리자 통계 고도화

이 기능들은 MVP 이후 단계적으로 추가합니다.

---

## 8. 개발 순서

### 1단계: FastAPI RAG 서버 개발

목표:

```text
문서 업로드
↓
문서 쪼개기
↓
임베딩 생성
↓
Vector DB 저장
↓
사용자 질문
↓
관련 문서 검색
↓
LLM 답변 생성
```

우선 API:

```text
POST /api/documents/upload
POST /api/rag/ask
POST /api/intent/classify
```

---

### 2단계: Spring Boot 메인 백엔드 개발

목표:

- 회사 관리
- 사용자 관리
- 상담방 관리
- 메시지 저장
- 문서 메타데이터 저장
- AI 서버 호출

우선 API:

```text
POST /api/auth/signup
POST /api/auth/login

POST /api/companies
GET  /api/companies/me

POST /api/conversations
GET  /api/conversations
GET  /api/conversations/{id}

POST /api/messages
GET  /api/conversations/{id}/messages

POST /api/documents
GET  /api/documents

POST /api/ai/ask
```

---

### 3단계: 관리자 페이지 개발

목표:

- 로그인
- 대시보드
- 상담 목록
- 상담 상세
- 문서 업로드
- AI 답변 추천 확인

---

### 4단계: 고객용 채팅 위젯 개발

목표:

- 고객사 홈페이지에 삽입 가능한 채팅 위젯
- `companyId` 기반 고객사 식별
- 메시지 전송
- AI 답변 출력

예상 삽입 코드:

```html
<script 
  src="https://your-domain.com/widget.js"
  data-company-id="1"
  data-widget-key="abc123">
</script>
```

---

### 5단계: Spring Boot ↔ FastAPI 연동

목표:

```text
고객 질문
↓
Spring Boot 메시지 저장
↓
FastAPI AI 서버 호출
↓
RAG 답변 생성
↓
Spring Boot 답변 저장
↓
프론트에 응답 반환
```

---

### 6단계: 회사별 데이터 분리

목표:

- 모든 주요 테이블에 `company_id` 적용
- 사용자 권한 체크 시 `company_id` 검증
- 문서 검색 시 해당 회사 문서만 검색
- Vector DB 검색 시 `company_id` 필터링

중요 사항:

```text
A 회사 고객 질문에 B 회사 문서가 검색되면 절대 안 된다.
```

---

### 7단계: 외부 채널 연동

MVP 이후 진행합니다.

우선순위:

```text
1. 웹 채팅
2. 카카오톡 챗봇 스킬
3. 카카오 상담톡
4. 이메일
5. 네이버톡톡
6. 인스타 DM
```

---

## 9. 주요 개념 정리

### RAG

RAG는 AI가 자기 지식만으로 답변하지 않고, 회사 문서나 FAQ를 검색한 뒤 그 내용을 근거로 답변하게 하는 방식입니다.

```text
질문
↓
관련 문서 검색
↓
검색 결과를 LLM에 전달
↓
답변 생성
```

---

### 임베딩

임베딩은 문장을 숫자 벡터로 변환하는 과정입니다.

예:

```text
"환불은 언제 되나요?"
↓
[0.12, -0.44, 0.78, ...]
```

---

### Vector DB

Vector DB는 임베딩된 문서 벡터를 저장하고, 질문과 의미적으로 비슷한 문서를 찾아주는 데이터베이스입니다.

예:

```text
질문: 돈 돌려받을 수 있나요?
검색 결과: 환불 정책 문서
```

---

### Retriever

Retriever는 Vector DB에서 관련 문서를 찾아오는 검색 담당입니다.

---

### Chain

Chain은 정해진 순서대로 실행되는 AI 작업 흐름입니다.

예:

```text
질문 입력
→ 문서 검색
→ 프롬프트 구성
→ LLM 호출
→ 답변 반환
```

---

### Agent

Agent는 상황에 따라 어떤 도구를 사용할지 스스로 판단하는 AI 구조입니다.

예:

```text
배송 문의 → 배송 DB 조회
환불 정책 문의 → RAG 검색
상담사 연결 요청 → 상담 티켓 생성
```

---

### Intent

Intent는 사용자의 의도입니다.

예:

```text
"배송 언제 와요?" → DELIVERY_TRACKING
"환불하고 싶어요" → REFUND_REQUEST
"상담사 연결해줘" → HUMAN_HANDOFF
```

---

## 10. 추천 DB 핵심 테이블

초기 핵심 테이블:

```text
companies
users
documents
conversations
messages
intents
channel_accounts
```

---

### companies

```text
id
name
plan
status
created_at
updated_at
```

---

### users

```text
id
company_id
email
password_hash
name
role
created_at
updated_at
```

---

### documents

```text
id
company_id
title
file_name
file_path
status
created_at
updated_at
```

---

### conversations

```text
id
company_id
channel
customer_id
status
assigned_agent_id
created_at
updated_at
```

---

### messages

```text
id
company_id
conversation_id
sender_type
content
message_type
ai_generated
created_at
```

---

### intents

```text
id
company_id
name
description
created_at
updated_at
```

---

### channel_accounts

```text
id
company_id
channel
channel_name
access_token
webhook_secret
status
created_at
updated_at
```

---

## 11. 실행 순서 예시

### 루트 폴더 생성

```bash
cd C:\Users\fadix\Desktop
mkdir ai-cs-platform
cd ai-cs-platform
```

---

### 기본 폴더 생성

```bash
mkdir backend-spring
mkdir ai-fastapi
mkdir frontend-admin
mkdir frontend-widget
mkdir infra
mkdir docs
mkdir prompts
```

---

### Git 초기화

```bash
git init
```

---

### 루트 README 생성

```bash
type nul > README.md
```

Git Bash 사용 시:

```bash
touch README.md
```

---

## 12. 개발 원칙

### 1. 한 번에 전체를 만들지 않는다

기능을 작게 쪼개서 개발합니다.

```text
AI 서버
→ Spring Boot
→ 관리자 페이지
→ 채팅 위젯
→ 연동
```

---

### 2. company_id를 항상 의식한다

모든 주요 데이터는 회사별로 분리되어야 합니다.

```text
company_id 없는 상담 데이터는 위험하다.
company_id 없는 문서 검색은 위험하다.
company_id 없는 권한 체크는 위험하다.
```

---

### 3. AI 답변은 처음부터 자동 전송하지 않는다

초기에는 다음 구조가 안전합니다.

```text
단순 FAQ → 자동응답
결제/환불/계정 문제 → AI 추천 답변 + 상담원 확인
불확실한 질문 → 상담원 연결
```

---

### 4. 카카오톡 연동은 나중에 한다

처음부터 카카오톡까지 붙이면 복잡도가 급격히 올라갑니다.

초기 순서:

```text
웹 채팅
→ RAG 답변
→ 관리자 페이지
→ 회사별 데이터 분리
→ 카카오톡 연동
```

---

### 5. 바이브 코딩은 모듈 단위로 사용한다

AI에게 전체 서비스를 한 번에 만들게 하지 않습니다.

좋은 방식:

```text
기능 하나씩 프롬프트 작성
→ 코드 생성
→ 실행
→ 오류 수정
→ 구조 검토
→ 다음 기능 진행
```

---

## 13. 향후 확장 계획

### Phase 1: MVP

- RAG AI 서버
- Spring Boot 기본 API
- 관리자 페이지
- 웹 채팅 위젯

### Phase 2: 멀티테넌트 SaaS

- 회사별 워크스페이스
- 회사별 문서 분리
- 회사별 상담 이력
- 위젯 코드 자동 발급

### Phase 3: CS 운영 자동화

- Intent 자동 분류
- AI 답변 추천
- 상담 품질 분석
- 자주 묻는 질문 자동 추출

### Phase 4: 외부 채널 연동

- 카카오톡 챗봇
- 카카오 상담톡
- 이메일
- 네이버톡톡
- 인스타 DM

### Phase 5: 수익화

- 요금제
- 월별 메시지 사용량 측정
- 고객사별 과금
- Enterprise 구축형 옵션

---

## 14. 최종 개발 목표

최종 목표는 다음과 같습니다.

```text
고객사가 가입한다.
↓
회사 워크스페이스가 생성된다.
↓
FAQ/PDF/정책 문서를 업로드한다.
↓
AI가 문서를 분석하고 RAG 검색 가능 상태로 만든다.
↓
고객사 사이트에 채팅 위젯을 붙인다.
↓
고객 질문에 AI가 답변한다.
↓
상담 이력이 관리자 페이지에 저장된다.
↓
필요하면 상담원이 개입한다.
↓
추후 카카오톡, 이메일 등 외부 채널도 한 곳에서 관리한다.
```

---

## 15. 현재 우선 작업

현재 가장 먼저 해야 할 일은 다음입니다.

```text
1. ai-fastapi 폴더 구성
2. FastAPI 서버 실행
3. 문서 업로드 API 생성
4. RAG 답변 API 생성
5. Chroma Vector DB 연결
6. 테스트 질문으로 답변 확인
```

Spring Boot와 React는 그 다음입니다.

---

## 16. 핵심 요약

```text
이 프로젝트는 웹 기반 AI CS SaaS이다.

초기 핵심은:
- FastAPI RAG 서버
- Spring Boot 상담 API
- React 관리자 페이지
- React 채팅 위젯

장기 확장은:
- 회사별 데이터 분리
- Intent 자동 분석
- 카카오톡 연동
- 요금제 과금
- 통합 상담함
```

---
