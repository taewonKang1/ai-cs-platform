# AI CS Platform 개발 구조 및 작업 순서 정리

## 0. 프로젝트 목표

이 프로젝트는 고객사의 FAQ, 문서, 정책, 상담 기록을 기반으로 고객 질문에 자동 응답하거나 상담원에게 답변을 추천하는 **웹 기반 AI CS SaaS 플랫폼**을 목표로 한다.

최종 목표는 단순 챗봇이 아니라 다음 기능을 가진 CS 운영 플랫폼이다.

```text
- 고객사별 관리자 페이지
- 고객용 웹 채팅 위젯
- 회사별 FAQ/PDF/문서 업로드
- RAG 기반 AI 답변
- Intent 분류
- 상담 이력 저장
- 상담원 전환
- 카카오톡/이메일/네이버톡톡 등 외부 채널 확장
- 회사별 데이터 분리
- 요금제/사용량 기반 과금 확장
```

---

## 1. 전체 아키텍처 개요

권장 구조는 다음과 같다.

```text
[고객]
  ├─ 웹 채팅 위젯
  ├─ 카카오톡 채널
  ├─ 이메일
  └─ 기타 외부 채널
        ↓
[Channel Adapter Layer]
        ↓
[Spring Boot Main Backend]
        ↓
[FastAPI AI Backend]
        ↓
[Vector DB / LLM / RAG]
        ↓
[통합 상담 DB]
        ↓
[React 관리자 페이지]
```

각 서버의 역할은 다음과 같다.

| 영역 | 기술 | 역할 |
|---|---|---|
| 관리자 웹 | React + TypeScript | 상담 목록, 문서 업로드, 회사 설정, AI 답변 확인 |
| 고객 위젯 | React/Vite Widget | 고객사 사이트에 붙이는 채팅창 |
| 메인 백엔드 | Spring Boot | 회원, 회사, 권한, 상담, 메시지, 문서 메타데이터 관리 |
| AI 서버 | FastAPI | RAG, 임베딩, Intent 분류, AI 답변 생성 |
| 일반 DB | MariaDB 또는 PostgreSQL | 회사, 사용자, 상담방, 메시지, 문서 정보 저장 |
| Vector DB | Chroma → Qdrant/pgvector 확장 | 회사별 문서 임베딩 저장 및 검색 |
| 외부 채널 | Kakao, Email, Naver TalkTalk 등 | 외부 CS 채널 연동 |

---

## 2. 최종 루트 폴더 구조

루트 프로젝트명은 `ai-cs-platform`으로 잡는다.

```text
ai-cs-platform/
│
├─ backend-spring/          # Spring Boot 메인 백엔드
│
├─ ai-fastapi/              # Python FastAPI AI/RAG 서버
│
├─ frontend-admin/          # React 관리자 페이지
│
├─ frontend-widget/         # 고객사 사이트에 붙일 채팅 위젯
│
├─ infra/                   # Docker, DB, 배포 설정
│
├─ docs/                    # 기획서, API 문서, DB 설계
│
├─ prompts/                 # Codex/Vibe 코딩용 프롬프트 저장
│
├─ .gitignore
└─ README.md
```

각 폴더의 역할은 다음과 같다.

| 폴더 | 역할 |
|---|---|
| `backend-spring` | 회원, 회사, 권한, 상담, 메시지, 문서 관리, AI 서버 호출 |
| `ai-fastapi` | RAG, 임베딩, 벡터DB 검색, Intent 분류, AI 답변 생성 |
| `frontend-admin` | 고객사 관리자/상담원 화면 |
| `frontend-widget` | 고객사 홈페이지에 삽입할 채팅 위젯 |
| `infra` | Docker Compose, DB, 배포 설정 |
| `docs` | 요구사항, 아키텍처, DB 설계, API 명세 |
| `prompts` | AI 코딩 도구에 넣을 작업 프롬프트 모음 |

---

## 3. 처음 폴더 생성 명령어

### Windows CMD 기준

```bat
cd C:\Users\fadix\Desktop
mkdir ai-cs-platform
cd ai-cs-platform

mkdir backend-spring
mkdir ai-fastapi
mkdir frontend-admin
mkdir frontend-widget
mkdir infra
mkdir docs
mkdir prompts

type nul > README.md
type nul > .gitignore
```

### Git Bash 기준

```bash
cd /c/Users/fadix/Desktop
mkdir ai-cs-platform
cd ai-cs-platform

mkdir backend-spring ai-fastapi frontend-admin frontend-widget infra docs prompts

touch README.md .gitignore
```

---

## 4. 개발 순서 요약

절대 한 번에 전체 기능을 만들려고 하지 않는다. 아래 순서대로 개발한다.

```text
1단계: ai-fastapi에서 RAG 단독 성공
2단계: backend-spring에서 상담/메시지/회사 API 생성
3단계: frontend-admin에서 관리자 페이지 생성
4단계: frontend-widget에서 고객 채팅 위젯 생성
5단계: Spring Boot ↔ FastAPI 연결
6단계: company_id 기반 회사별 데이터 분리
7단계: 웹 위젯 자동 발급
8단계: 상담 이력/AI 답변 추천 고도화
9단계: 카카오톡 챗봇 스킬 연동
10단계: 상담톡/이메일/외부 채널 확장
11단계: 요금제/결제/사용량 과금
12단계: 운영 로그/모니터링/보안 강화
```

---

## 5. 1단계: ai-fastapi 구조

AI 서버는 가장 먼저 만든다. 이 서비스의 핵심은 RAG 기반 답변이기 때문이다.

### 5.1 역할

```text
- PDF/문서 업로드
- 문서 텍스트 추출
- 문서 쪼개기
- 임베딩 생성
- 벡터DB 저장
- 고객 질문 검색
- RAG 답변 생성
- Intent 분류
```

### 5.2 폴더 구조

```text
ai-fastapi/
│
├─ app/
│   ├─ main.py
│   │
│   ├─ api/
│   │   ├─ rag_router.py
│   │   ├─ intent_router.py
│   │   └─ document_router.py
│   │
│   ├─ core/
│   │   ├─ config.py
│   │   └─ security.py
│   │
│   ├─ services/
│   │   ├─ rag_service.py
│   │   ├─ embedding_service.py
│   │   ├─ intent_service.py
│   │   └─ document_service.py
│   │
│   ├─ vectorstore/
│   │   └─ chroma_store.py
│   │
│   ├─ schemas/
│   │   ├─ rag_schema.py
│   │   └─ intent_schema.py
│   │
│   └─ utils/
│       └─ text_splitter.py
│
├─ data/
│   ├─ uploads/
│   └─ chroma/
│
├─ tests/
│
├─ .env
├─ requirements.txt
└─ README.md
```

### 5.3 생성 명령어

Windows CMD:

```bat
cd C:\Users\fadix\Desktop\ai-cs-platform\ai-fastapi

mkdir app
mkdir app\api
mkdir app\core
mkdir app\services
mkdir app\vectorstore
mkdir app\schemas
mkdir app\utils
mkdir data
mkdir data\uploads
mkdir data\chroma
mkdir tests

type nul > app\main.py
type nul > app\core\config.py
type nul > app\core\security.py
type nul > app\api\rag_router.py
type nul > app\api\document_router.py
type nul > app\api\intent_router.py
type nul > app\services\rag_service.py
type nul > app\services\embedding_service.py
type nul > app\services\document_service.py
type nul > app\services\intent_service.py
type nul > app\vectorstore\chroma_store.py
type nul > app\schemas\rag_schema.py
type nul > app\schemas\intent_schema.py
type nul > app\utils\text_splitter.py
type nul > requirements.txt
type nul > .env
type nul > README.md
```

Git Bash:

```bash
cd /c/Users/fadix/Desktop/ai-cs-platform/ai-fastapi

mkdir -p app/api app/core app/services app/vectorstore app/schemas app/utils data/uploads data/chroma tests

touch app/main.py \
  app/core/config.py \
  app/core/security.py \
  app/api/rag_router.py \
  app/api/document_router.py \
  app/api/intent_router.py \
  app/services/rag_service.py \
  app/services/embedding_service.py \
  app/services/document_service.py \
  app/services/intent_service.py \
  app/vectorstore/chroma_store.py \
  app/schemas/rag_schema.py \
  app/schemas/intent_schema.py \
  app/utils/text_splitter.py \
  requirements.txt .env README.md
```

### 5.4 ai-fastapi 1차 API

처음에는 아래 API만 만든다.

```text
POST /api/documents/upload      # 문서 업로드 및 벡터DB 저장
POST /api/rag/ask               # 질문 입력 → RAG 답변 반환
POST /api/intent/classify       # 질문 입력 → intent 분류
GET  /health                    # 서버 상태 확인
```

---

## 6. 2단계: backend-spring 구조

Spring Boot는 서비스의 중심 백엔드다.

### 6.1 역할

```text
- 회원가입/로그인
- 회사/워크스페이스 관리
- 관리자/상담원 권한 관리
- 상담방 관리
- 메시지 저장
- 문서 메타데이터 관리
- FastAPI AI 서버 호출
- 웹 채팅 위젯 API 제공
- 카카오톡/외부 채널 연동 확장
```

### 6.2 폴더 구조

```text
backend-spring/
│
├─ src/main/java/com/aics/platform/
│   ├─ AicsPlatformApplication.java
│   │
│   ├─ common/
│   │   ├─ response/
│   │   ├─ exception/
│   │   └─ config/
│   │
│   ├─ auth/
│   │   ├─ controller/
│   │   ├─ service/
│   │   ├─ dto/
│   │   └─ security/
│   │
│   ├─ company/
│   │   ├─ controller/
│   │   ├─ service/
│   │   ├─ repository/
│   │   ├─ entity/
│   │   └─ dto/
│   │
│   ├─ user/
│   │   ├─ controller/
│   │   ├─ service/
│   │   ├─ repository/
│   │   ├─ entity/
│   │   └─ dto/
│   │
│   ├─ conversation/
│   │   ├─ controller/
│   │   ├─ service/
│   │   ├─ repository/
│   │   ├─ entity/
│   │   └─ dto/
│   │
│   ├─ message/
│   │   ├─ controller/
│   │   ├─ service/
│   │   ├─ repository/
│   │   ├─ entity/
│   │   └─ dto/
│   │
│   ├─ document/
│   │   ├─ controller/
│   │   ├─ service/
│   │   ├─ repository/
│   │   ├─ entity/
│   │   └─ dto/
│   │
│   ├─ ai/
│   │   ├─ client/
│   │   ├─ service/
│   │   └─ dto/
│   │
│   └─ channel/
│       ├─ webchat/
│       ├─ kakao/
│       └─ common/
│
├─ src/main/resources/
│   ├─ application.yml
│   └─ application-local.yml
│
├─ build.gradle
└─ README.md
```

### 6.3 Spring Boot 1차 API

```text
# Auth
POST /api/auth/signup
POST /api/auth/login
GET  /api/auth/me

# Company
POST /api/companies
GET  /api/companies/me
PATCH /api/companies/me

# Conversation
POST /api/conversations
GET  /api/conversations
GET  /api/conversations/{id}
PATCH /api/conversations/{id}/status

# Message
POST /api/messages
GET  /api/conversations/{id}/messages

# Document
POST /api/documents
GET  /api/documents
DELETE /api/documents/{id}

# AI
POST /api/ai/ask
POST /api/ai/intent

# Widget
POST /api/widget/conversations
POST /api/widget/messages
GET  /api/widget/conversations/{id}/messages
```

---

## 7. 3단계: frontend-admin 구조

관리자 페이지는 고객사 운영자가 사용하는 화면이다.

### 7.1 역할

```text
- 로그인
- 대시보드
- 상담 목록
- 상담 상세
- AI 답변 추천 확인
- 문서 업로드
- 회사 설정
- 위젯 코드 확인
```

### 7.2 폴더 구조

```text
frontend-admin/
│
├─ src/
│   ├─ main.tsx
│   ├─ App.tsx
│   │
│   ├─ api/
│   │   ├─ client.ts
│   │   ├─ authApi.ts
│   │   ├─ conversationApi.ts
│   │   ├─ documentApi.ts
│   │   └─ aiApi.ts
│   │
│   ├─ pages/
│   │   ├─ LoginPage.tsx
│   │   ├─ DashboardPage.tsx
│   │   ├─ ConversationsPage.tsx
│   │   ├─ ConversationDetailPage.tsx
│   │   ├─ DocumentsPage.tsx
│   │   └─ SettingsPage.tsx
│   │
│   ├─ components/
│   │   ├─ layout/
│   │   ├─ chat/
│   │   ├─ document/
│   │   └─ common/
│   │
│   ├─ hooks/
│   │   ├─ useAuth.ts
│   │   └─ useConversations.ts
│   │
│   ├─ stores/
│   │   └─ authStore.ts
│   │
│   ├─ types/
│   │   ├─ auth.ts
│   │   ├─ conversation.ts
│   │   ├─ message.ts
│   │   └─ document.ts
│   │
│   └─ styles/
│       └─ global.css
│
├─ .env
├─ package.json
└─ README.md
```

### 7.3 1차 화면 목록

```text
1. LoginPage
2. DashboardPage
3. ConversationsPage
4. ConversationDetailPage
5. DocumentsPage
6. SettingsPage
```

처음에는 디자인보다 작동을 우선한다.

---

## 8. 4단계: frontend-widget 구조

고객사 사이트에 붙이는 채팅 위젯이다.

### 8.1 목표

고객사가 자기 사이트에 아래 코드만 붙이면 채팅창이 뜨는 구조를 목표로 한다.

```html
<script 
  src="https://your-domain.com/widget.js"
  data-company-id="1"
  data-widget-key="abc123">
</script>
```

### 8.2 폴더 구조

```text
frontend-widget/
│
├─ src/
│   ├─ main.tsx
│   ├─ Widget.tsx
│   │
│   ├─ api/
│   │   └─ widgetApi.ts
│   │
│   ├─ components/
│   │   ├─ ChatButton.tsx
│   │   ├─ ChatWindow.tsx
│   │   ├─ MessageList.tsx
│   │   └─ MessageInput.tsx
│   │
│   ├─ types/
│   │   └─ widget.ts
│   │
│   └─ styles/
│       └─ widget.css
│
├─ package.json
├─ vite.config.ts
└─ README.md
```

### 8.3 1차 기능

```text
- 오른쪽 하단 채팅 버튼
- 채팅창 열기/닫기
- 메시지 입력
- 메시지 전송
- AI 답변 표시
- conversationId 유지
- companyId 전달
```

---

## 9. infra 구조

초기에는 DB만 Docker로 띄워도 충분하다.

```text
infra/
│
├─ docker-compose.yml
├─ mysql/
│   └─ init.sql
└─ README.md
```

초기 선택지는 다음과 같다.

```text
초기 쉬운 선택:
- MariaDB + Chroma

나중에 확장:
- PostgreSQL + pgvector
- Qdrant
- Qdrant Cloud
```

---

## 10. docs 구조

설계 문서는 계속 유지해야 한다.

```text
docs/
│
├─ 00-overview.md
├─ 01-requirements.md
├─ 02-architecture.md
├─ 03-database-design.md
├─ 04-api-spec.md
├─ 05-rag-design.md
├─ 06-intent-design.md
└─ 07-development-roadmap.md
```

처음에는 아래 3개부터 작성한다.

```text
00-overview.md
03-database-design.md
04-api-spec.md
```

---

## 11. prompts 구조

바이브 코딩 또는 Codex에 넣을 프롬프트를 저장한다.

```text
prompts/
│
├─ 01-ai-fastapi-rag.md
├─ 02-spring-boot-backend.md
├─ 03-react-admin.md
├─ 04-chat-widget.md
├─ 05-integration.md
└─ 06-refactoring.md
```

이 폴더를 따로 두면 AI에게 어떤 작업을 시켰는지 추적하기 쉽다.

---

## 12. 핵심 DB 설계 초안

모든 핵심 테이블에는 `company_id`를 붙여야 한다. 회사별 데이터 분리가 핵심이다.

### 12.1 companies

```text
companies
- id
- name
- plan
- status
- created_at
- updated_at
```

### 12.2 users

```text
users
- id
- company_id
- email
- password_hash
- name
- role
- created_at
- updated_at
```

역할 예시:

```text
OWNER
ADMIN
AGENT
```

### 12.3 documents

```text
documents
- id
- company_id
- title
- file_name
- file_path
- status
- created_at
- updated_at
```

### 12.4 conversations

```text
conversations
- id
- company_id
- channel
- external_conversation_id
- customer_id
- status
- assigned_agent_id
- created_at
- updated_at
```

채널 예시:

```text
WEB
KAKAO
EMAIL
NAVER_TALKTALK
INSTAGRAM
```

### 12.5 messages

```text
messages
- id
- company_id
- conversation_id
- channel
- external_message_id
- sender_type
- content
- message_type
- ai_generated
- created_at
```

발신자 타입 예시:

```text
CUSTOMER
AI
AGENT
SYSTEM
```

### 12.6 intents

```text
intents
- id
- company_id
- name
- korean_name
- description
- required_action
- active
- created_at
- updated_at
```

### 12.7 channel_accounts

```text
channel_accounts
- id
- company_id
- channel
- channel_name
- access_token
- webhook_secret
- status
- created_at
- updated_at
```

---

## 13. RAG 처리 흐름

```text
관리자 문서 업로드
↓
Spring Boot가 문서 메타데이터 저장
↓
FastAPI로 문서 전달
↓
FastAPI가 텍스트 추출
↓
Text Splitter로 문서 쪼개기
↓
임베딩 생성
↓
Vector DB에 company_id와 함께 저장
↓
고객 질문 입력
↓
질문 임베딩
↓
company_id 기준으로 벡터 검색
↓
관련 문서 검색
↓
LLM 답변 생성
↓
답변 반환
↓
상담 메시지 DB 저장
```

가장 중요한 보안 조건:

```text
A 회사 고객 질문이 들어오면 A 회사 문서만 검색해야 한다.
B 회사 문서가 절대 검색되면 안 된다.
```

---

## 14. Intent 처리 흐름

```text
고객 질문 입력
↓
Intent Classifier 실행
↓
Intent 결과 확인
↓
처리 방식 결정
```

초기 Intent 목록은 다음 정도로 잡는다.

```text
FAQ_QUESTION        일반 FAQ/정책 질문
REFUND_POLICY       환불 정책 문의
REFUND_REQUEST      환불 요청
ORDER_TRACKING      주문/배송 조회
PAYMENT_ISSUE       결제 문제
LOGIN_ISSUE         로그인 문제
HUMAN_HANDOFF       상담사 연결
SMALL_TALK          잡담
UNKNOWN             의도 불명확
```

처리 방식 예시:

| Intent | 처리 방식 |
|---|---|
| `FAQ_QUESTION` | RAG 검색 후 답변 |
| `REFUND_POLICY` | 환불 정책 문서 RAG 검색 |
| `REFUND_REQUEST` | 주문 DB 조회 또는 상담원 연결 |
| `ORDER_TRACKING` | 배송 API/DB 조회 |
| `PAYMENT_ISSUE` | 상담원 연결 우선 |
| `HUMAN_HANDOFF` | 상담 티켓 생성 |
| `UNKNOWN` | 추가 질문 또는 상담원 연결 |

---

## 15. MVP 범위

처음 만들 MVP는 아래까지만 잡는다.

### 15.1 AI 서버

```text
- 문서 업로드
- 텍스트 추출
- 문서 쪼개기
- 임베딩
- Chroma 저장
- RAG 답변
- Intent 분류 기본형
```

### 15.2 Spring Boot

```text
- 회사 생성
- 사용자 생성
- 상담방 생성
- 메시지 저장
- 문서 메타데이터 저장
- FastAPI 호출
```

### 15.3 관리자 웹

```text
- 로그인
- 상담 목록
- 상담 상세
- 문서 업로드
- AI 답변 확인
```

### 15.4 고객 위젯

```text
- 채팅 버튼
- 메시지 입력
- AI 답변 표시
- conversationId 유지
```

---

## 16. MVP에서 제외할 것

초기에는 아래 기능을 하지 않는다.

```text
- 카카오톡 상담톡 상용 연동
- 결제/요금제
- 복잡한 권한 관리
- 상담원 자동 배정
- CRM/ERP 연동
- 주문 DB 커스텀 연동
- 고급 Agent
- 대규모 모니터링
- 모바일 앱
- 데스크톱 앱
```

이 기능들은 MVP 이후 단계로 미룬다.

---

## 17. 단계별 로드맵

### Phase 1. RAG 프로토타입

목표:

```text
PDF 또는 텍스트 문서를 업로드하고 질문하면 답변이 나오는 AI 서버 완성
```

완료 기준:

```text
POST /api/documents/upload 작동
POST /api/rag/ask 작동
Chroma에 문서 저장 확인
질문에 대해 문서 기반 답변 반환
```

---

### Phase 2. Spring Boot 메인 서버

목표:

```text
회사, 사용자, 상담방, 메시지, 문서 메타데이터 관리 API 완성
```

완료 기준:

```text
회사 생성 가능
상담방 생성 가능
메시지 저장 가능
Spring Boot에서 FastAPI 호출 가능
```

---

### Phase 3. 관리자 페이지

목표:

```text
상담원이 웹에서 상담 목록과 메시지를 확인할 수 있는 화면 완성
```

완료 기준:

```text
로그인 화면
상담 목록 화면
상담 상세 화면
문서 업로드 화면
AI 답변 확인 화면
```

---

### Phase 4. 고객 채팅 위젯

목표:

```text
고객사 사이트에 붙일 수 있는 채팅 UI 완성
```

완료 기준:

```text
채팅창 열기/닫기
메시지 전송
AI 답변 표시
conversationId 유지
companyId 전달
```

---

### Phase 5. 멀티테넌트 분리

목표:

```text
회사별 문서, 상담, 메시지, AI 검색이 분리되는 구조 완성
```

완료 기준:

```text
모든 주요 테이블에 company_id 적용
RAG 검색 시 company_id 필터 적용
A 회사 질문에 B 회사 문서가 검색되지 않음
```

---

### Phase 6. 웹 위젯 자동 발급

목표:

```text
고객사가 관리자 페이지에서 위젯 스크립트를 확인하고 자기 사이트에 붙일 수 있게 함
```

완료 기준:

```text
회사별 widget_key 생성
스크립트 코드 표시
company_id/widget_key 검증
```

---

### Phase 7. 카카오톡 연동

목표:

```text
카카오톡 채널 챗봇 또는 상담톡 메시지를 네 서버로 연결
```

우선순위:

```text
1. 카카오 챗봇 스킬 연동
2. 카카오 상담톡 API/파트너 연동
3. 통합 상담함에 카카오 메시지 표시
```

---

## 18. 바이브 코딩 사용 전략

바이브 코딩으로 전체를 한 번에 만들려고 하면 코드 품질이 떨어질 수 있다.

권장 방식:

```text
1. 기능을 작게 쪼갠다.
2. 한 번에 한 모듈만 생성한다.
3. 생성된 코드를 직접 실행한다.
4. 오류를 수정한다.
5. 테스트가 되면 다음 모듈로 넘어간다.
```

역할 분담은 다음처럼 생각한다.

```text
AI = 코드 생산자
사용자 = 기획자 + 구조 결정자 + 검수자
ChatGPT = 설계 보조 + 프롬프트 작성 + 오류 분석 + 코드 리뷰 보조
```

---

## 19. Git 관리 추천

루트 폴더에서 Git을 관리한다.

```bash
git init
```

초기 `.gitignore` 예시:

```gitignore
# OS
.DS_Store
Thumbs.db

# Env
.env
*.env

# Python
__pycache__/
*.pyc
.venv/
venv/

# Node
node_modules/
dist/
.vite/

# Java/Gradle
.gradle/
build/
out/

# IDE
.idea/
.vscode/

# Data
ai-fastapi/data/chroma/
ai-fastapi/data/uploads/

# Logs
*.log
```

커밋 단위 예시:

```text
git commit -m "init project structure"
git commit -m "add fastapi rag prototype"
git commit -m "add spring conversation api"
git commit -m "add admin conversation page"
git commit -m "add chat widget prototype"
```

---

## 20. 최종 작업 순서 체크리스트

```text
[ ] ai-cs-platform 루트 폴더 생성
[ ] backend-spring 폴더 생성
[ ] ai-fastapi 폴더 생성
[ ] frontend-admin 폴더 생성
[ ] frontend-widget 폴더 생성
[ ] infra 폴더 생성
[ ] docs 폴더 생성
[ ] prompts 폴더 생성
[ ] ai-fastapi 기본 구조 생성
[ ] FastAPI 서버 실행 확인
[ ] 문서 업로드 API 구현
[ ] RAG 질문 API 구현
[ ] Intent 분류 API 구현
[ ] Spring Boot 프로젝트 생성
[ ] Company/User/Conversation/Message Entity 설계
[ ] Spring Boot에서 FastAPI 호출 구현
[ ] React 관리자 페이지 생성
[ ] 상담 목록/상세 화면 구현
[ ] 문서 업로드 화면 구현
[ ] 고객 채팅 위젯 구현
[ ] company_id 기반 데이터 분리
[ ] 위젯 코드 발급
[ ] 카카오톡 연동 검토
```

---

## 21. 지금 당장 해야 할 첫 번째 작업

가장 먼저 할 일은 `ai-fastapi`에서 RAG 서버를 성공시키는 것이다.

첫 목표는 다음 하나다.

```text
문서 하나를 업로드하고, 그 문서 내용에 대해 질문하면 AI가 문서 기반으로 답변하게 만들기
```

이게 성공하면 나머지는 웹 서비스로 감싸는 작업이다.

---

## 22. 핵심 결론

이 프로젝트는 다음 구조로 진행한다.

```text
ai-cs-platform/
├─ ai-fastapi        # AI/RAG 먼저
├─ backend-spring    # 서비스 백엔드
├─ frontend-admin    # 관리자 화면
├─ frontend-widget   # 고객용 채팅 위젯
├─ infra             # DB/배포
├─ docs              # 설계 문서
└─ prompts           # 바이브 코딩 프롬프트
```

개발 순서는 다음과 같다.

```text
1. ai-fastapi에서 RAG 먼저 성공
2. backend-spring에서 상담/메시지 API 만들기
3. frontend-admin에서 관리자 화면 만들기
4. frontend-widget에서 고객 채팅창 만들기
5. Spring Boot가 FastAPI를 호출하게 연결
6. company_id 기반으로 회사별 데이터 분리
7. 카카오톡 연동은 그 다음
```

초기 목표는 상용 서비스가 아니라 **작동하는 AI CS SaaS MVP**다.

