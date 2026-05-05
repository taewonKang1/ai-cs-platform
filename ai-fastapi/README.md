# AI CS FastAPI Server

AI CS Platform의 AI/RAG 서버입니다.

이 서버는 고객사의 문서를 기반으로 고객 질문에 답변하는 AI 서버입니다.

---

## 1. 주요 역할

- Intent 분류
- 문서 읽기
- 문서 chunk 분리
- Embedding 생성
- Chroma Vector DB 저장
- `company_id` 기반 문서 검색
- RAG 답변 생성
- 상담원 연결 routing
- Groq/OpenAI/Gemini/Claude provider 확장 구조

---

## 2. 현재 기술 스택

- Python
- FastAPI
- uv
- LangChain
- Chroma
- HuggingFace Embeddings
- Groq LLM
- Pydantic Settings

---

## 3. 폴더 구조

```text
ai-fastapi/
│
├─ app/
│   ├─ main.py
│   │
│   ├─ api/
│   │   ├─ __init__.py
│   │   ├─ document_router.py
│   │   ├─ intent_router.py
│   │   └─ rag_router.py
│   │
│   ├─ core/
│   │   ├─ __init__.py
│   │   ├─ config.py
│   │   └─ security.py
│   │
│   ├─ schemas/
│   │   ├─ __init__.py
│   │   ├─ document_schema.py
│   │   ├─ intent_schema.py
│   │   └─ rag_schema.py
│   │
│   ├─ services/
│   │   ├─ __init__.py
│   │   ├─ confidence_service.py
│   │   ├─ document_service.py
│   │   ├─ embedding_service.py
│   │   ├─ handoff_service.py
│   │   ├─ intent_service.py
│   │   ├─ rag_service.py
│   │   └─ routing_service.py
│   │
│   ├─ vectorstore/
│   │   ├─ __init__.py
│   │   └─ chroma_store.py
│   │
│   ├─ utils/
│   │   ├─ __init__.py
│   │   └─ text_splitter.py
│   │
│   └─ llm/
│       ├─ __init__.py
│       ├─ base.py
│       ├─ groq_provider.py
│       ├─ openai_provider.py
│       ├─ gemini_provider.py
│       ├─ claude_provider.py
│       └─ router.py
│
├─ data/
│   ├─ uploads/
│   └─ chroma/
│
├─ tests/
│   └─ test_requests.http
│
├─ .env.example
├─ .gitignore
├─ README.md
├─ pyproject.toml
└─ uv.lock
```

---

## 4. 로컬 실행 준비

프로젝트 폴더로 이동합니다.

```bash
cd ai-fastapi
```

의존성을 설치합니다.

```bash
uv sync
```

`.env.example` 파일을 복사해서 `.env` 파일을 생성합니다.

Windows CMD:

```bash
copy .env.example .env
```

PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS/Linux:

```bash
cp .env.example .env
```

---

## 5. `.env` 예시

```env
# Server
APP_NAME=AI CS FastAPI Server
ENV=local

# Storage
UPLOAD_DIR=./data/uploads
CHROMA_DIR=./data/chroma
CHROMA_COLLECTION=aics_documents

# Internal API Auth
INTERNAL_API_KEY=dev-internal-key

# Embedding
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

# LLM Provider
# available values: groq, openai, gemini, claude
LLM_PROVIDER=groq

# Groq
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-120b

# OpenAI - later
OPENAI_API_KEY=
OPENAI_MODEL=

# Gemini - later
GOOGLE_API_KEY=
GEMINI_MODEL=

# Claude - later
ANTHROPIC_API_KEY=
CLAUDE_MODEL=
```

주의:

```text
.env는 GitHub에 올리지 않습니다.
.env.example만 GitHub에 올립니다.
```

---

## 6. 서버 실행

```bash
uv run uvicorn app.main:app --reload --port 8000
```

정상 실행 후 아래 주소로 접속합니다.

```text
http://127.0.0.1:8000
http://127.0.0.1:8000/docs
http://127.0.0.1:8000/api/ai/health
```

---

## 7. API 목록

### Health Check

```http
GET /api/ai/health
```

### Internal API Key Test

```http
GET /api/ai/internal-test
```

### Intent 분류

```http
POST /api/ai/intent/classify
```

### 문서 인덱싱

```http
POST /api/ai/documents/index
```

### RAG 검색

```http
POST /api/ai/rag/search
```

### RAG 답변 생성

```http
POST /api/ai/rag/ask
```

---

## 8. 전체 처리 흐름

```text
고객 질문
↓
Intent 분류
↓
Routing 판단
├─ SMALL_TALK
│  └─ 정적 응답
│
├─ REFUND_REQUEST / PAYMENT_ISSUE / LOGIN_ISSUE / HUMAN_HANDOFF / UNKNOWN
│  └─ 상담원 연결
│
└─ FAQ_QUESTION / REFUND_POLICY / DELIVERY_TRACKING
   └─ RAG 검색
      ↓
      Chroma 검색
      ↓
      Context 구성
      ↓
      LLM Provider 호출
      ↓
      답변 반환
```

---

## 9. 테스트 문서 생성

`data/` 폴더는 GitHub에 올라가지 않기 때문에 로컬에서 직접 생성해야 합니다.

Windows CMD:

```bash
mkdir data
mkdir data\uploads
mkdir data\chroma
```

PowerShell:

```powershell
New-Item data -ItemType Directory
New-Item data\uploads -ItemType Directory
New-Item data\chroma -ItemType Directory
```

macOS/Linux:

```bash
mkdir -p data/uploads data/chroma
```

테스트 문서 파일을 생성합니다.

파일 위치:

```text
data/uploads/refund-policy.txt
```

내용 예시:

```txt
환불 정책

디지털 상품은 결제 후 24시간 이내이며, 사용하지 않은 경우에만 환불 가능합니다.

구독 상품은 다음 결제일 전까지 해지할 수 있습니다. 이미 결제된 이번 달 구독료는 사용 여부에 따라 환불이 제한될 수 있습니다.

이미 사용한 쿠폰이나 다운로드가 완료된 상품은 환불이 제한될 수 있습니다.

환불 접수는 주문번호 확인 후 상담원이 처리합니다.

결제 오류나 중복 결제 문제는 결제 내역 확인이 필요하므로 상담원 연결이 필요합니다.
```

---

## 10. API 테스트 순서

Swagger 접속:

```text
http://127.0.0.1:8000/docs
```

---

### 10-1. Health Check

```http
GET /api/ai/health
```

예상 응답:

```json
{
  "status": "ok",
  "appName": "AI CS FastAPI Server",
  "env": "local",
  "message": "AI FastAPI server is running"
}
```

---

### 10-2. Intent 분류 테스트

```http
POST /api/ai/intent/classify
```

Body:

```json
{
  "companyId": 1,
  "message": "환불 가능한가요?"
}
```

예상 응답:

```json
{
  "intentName": "REFUND_POLICY",
  "confidence": 0.88,
  "handlingType": "RAG",
  "reason": "환불 정책 또는 환불 조건을 묻는 문의입니다."
}
```

실제 환불 요청 테스트:

```json
{
  "companyId": 1,
  "message": "환불해 주세요"
}
```

예상 응답:

```json
{
  "intentName": "REFUND_REQUEST",
  "confidence": 0.9,
  "handlingType": "HUMAN_HANDOFF",
  "reason": "고객이 실제 환불 또는 결제 취소 처리를 요청했습니다."
}
```

---

### 10-3. 문서 인덱싱 테스트

```http
POST /api/ai/documents/index
```

Body:

```json
{
  "companyId": 1,
  "documentId": 10,
  "filePath": "./data/uploads/refund-policy.txt",
  "title": "환불 정책"
}
```

예상 응답:

```json
{
  "documentId": 10,
  "status": "READY",
  "chunkCount": 1,
  "sampleChunks": [
    "환불 정책..."
  ]
}
```

문서가 길면 `chunkCount`가 2 이상 나올 수 있습니다.

---

### 10-4. RAG 검색 테스트

```http
POST /api/ai/rag/search
```

Body:

```json
{
  "companyId": 1,
  "question": "환불 가능한가요?",
  "topK": 5
}
```

예상 응답:

```json
{
  "query": "환불 가능한가요?",
  "sources": [
    {
      "documentId": 10,
      "chunkId": "company_1_doc_10_chunk_0",
      "title": "환불 정책",
      "score": 0.1,
      "content": "환불 정책..."
    }
  ]
}
```

---

### 10-5. RAG 답변 생성 테스트

```http
POST /api/ai/rag/ask
```

Body:

```json
{
  "companyId": 1,
  "conversationId": 100,
  "question": "환불 가능한가요?",
  "topK": 5
}
```

예상 응답:

```json
{
  "answer": "환불은 아래 조건을 만족할 경우 가능합니다...",
  "intentName": "REFUND_POLICY",
  "handlingType": "RAG",
  "confidence": 0.8,
  "sources": [
    {
      "documentId": 10,
      "chunkId": "company_1_doc_10_chunk_0",
      "title": "환불 정책",
      "score": 0.1
    }
  ],
  "llmProvider": "groq",
  "llmModel": "openai/gpt-oss-120b"
}
```

---

### 10-6. 상담원 연결 테스트

```http
POST /api/ai/rag/ask
```

Body:

```json
{
  "companyId": 1,
  "conversationId": 100,
  "question": "환불해 주세요",
  "topK": 5
}
```

예상 응답:

```json
{
  "answer": "환불 접수는 주문 정보와 사용 여부 확인이 필요합니다. 상담원에게 연결해드릴게요.",
  "intentName": "REFUND_REQUEST",
  "handlingType": "HUMAN_HANDOFF",
  "confidence": 0.9,
  "sources": [],
  "llmProvider": null,
  "llmModel": null
}
```

---

### 10-7. 인사 메시지 테스트

```http
POST /api/ai/rag/ask
```

Body:

```json
{
  "companyId": 1,
  "conversationId": 100,
  "question": "안녕하세요",
  "topK": 5
}
```

예상 응답:

```json
{
  "answer": "안녕하세요. 고객지원 AI입니다. 궁금한 내용을 입력해주시면 등록된 문서를 기준으로 안내드릴게요.",
  "intentName": "SMALL_TALK",
  "handlingType": "STATIC_RESPONSE",
  "confidence": 0.75,
  "sources": [],
  "llmProvider": null,
  "llmModel": null
}
```

---

## 11. LLM Provider 구조

```text
app/llm/
├─ base.py
├─ groq_provider.py
├─ openai_provider.py
├─ gemini_provider.py
├─ claude_provider.py
└─ router.py
```

현재 기본 provider:

```env
LLM_PROVIDER=groq
```

현재 추천 Groq 모델:

```env
GROQ_MODEL=openai/gpt-oss-120b
```

비용 절약 테스트용:

```env
GROQ_MODEL=openai/gpt-oss-20b
```

---

## 12. Provider 변경 방법

### 12-1. Groq 사용

기본값입니다.

```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

필요 패키지:

```bash
uv add langchain-groq langchain-core
```

이미 `pyproject.toml`과 `uv.lock`에 반영되어 있다면 다른 기기에서는 `uv sync`만 하면 됩니다.

---

### 12-2. OpenAI 사용

패키지 추가:

```bash
uv add langchain-openai
```

`.env` 수정:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=your_openai_model
```

패키지 추가 후 commit:

```bash
git add pyproject.toml uv.lock
git commit -m "Add OpenAI provider dependency"
```

---

### 12-3. Gemini 사용

패키지 추가:

```bash
uv add langchain-google-genai
```

`.env` 수정:

```env
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your_google_api_key
GEMINI_MODEL=your_gemini_model
```

패키지 추가 후 commit:

```bash
git add pyproject.toml uv.lock
git commit -m "Add Gemini provider dependency"
```

---

### 12-4. Claude 사용

패키지 추가:

```bash
uv add langchain-anthropic
```

`.env` 수정:

```env
LLM_PROVIDER=claude
ANTHROPIC_API_KEY=your_anthropic_api_key
CLAUDE_MODEL=your_claude_model
```

패키지 추가 후 commit:

```bash
git add pyproject.toml uv.lock
git commit -m "Add Claude provider dependency"
```

---

## 13. 다른 기기에서 Git Clone 후 실행 방법

다른 PC에서 처음 실행할 때는 `uv add`를 다시 실행하는 것이 아니라, 기본적으로 `uv sync`를 사용합니다.

`uv add`는 새 패키지를 프로젝트에 추가할 때만 사용합니다.

---

### 13-1. 프로젝트 clone

```bash
git clone <YOUR_REPOSITORY_URL>
cd ai-fastapi
```

예시:

```bash
git clone https://github.com/your-name/ai-fastapi.git
cd ai-fastapi
```

---

### 13-2. uv 설치 확인

```bash
uv --version
```

버전이 나오면 설치 완료입니다.

설치되어 있지 않다면 Windows PowerShell에서 다음 명령어로 설치할 수 있습니다.

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

설치 후 터미널을 새로 열고 다시 확인합니다.

```bash
uv --version
```

---

### 13-3. 의존성 설치

```bash
uv sync
```

이 명령어는 `pyproject.toml`과 `uv.lock`을 기준으로 필요한 패키지를 설치합니다.

clone 후에는 일반적으로 아래 명령어들을 다시 실행하지 않습니다.

```bash
uv add fastapi
uv add langchain-chroma
uv add langchain-groq
uv add sentence-transformers
```

위 명령어들은 새 라이브러리를 프로젝트에 추가할 때만 사용합니다.

---

### 13-4. `.env` 생성

`.env`는 GitHub에 올라가지 않기 때문에 clone한 기기에서 직접 만들어야 합니다.

Windows CMD:

```bash
copy .env.example .env
```

PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS/Linux:

```bash
cp .env.example .env
```

그 후 `.env` 파일을 열어 API 키를 입력합니다.

```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

API 키가 없으면 비워둘 수 있습니다.

```env
GROQ_API_KEY=
```

이 경우 실제 LLM 호출 대신 fallback 답변이 반환될 수 있습니다.

---

### 13-5. 로컬 데이터 폴더 생성

`data/` 폴더는 `.gitignore`에 포함되어 GitHub에 올라가지 않습니다.

clone한 기기에서 직접 생성해야 합니다.

Windows CMD:

```bash
mkdir data
mkdir data\uploads
mkdir data\chroma
```

PowerShell:

```powershell
New-Item data -ItemType Directory
New-Item data\uploads -ItemType Directory
New-Item data\chroma -ItemType Directory
```

macOS/Linux:

```bash
mkdir -p data/uploads data/chroma
```

---

### 13-6. 테스트 문서 생성

파일 위치:

```text
data/uploads/refund-policy.txt
```

내용 예시:

```txt
환불 정책

디지털 상품은 결제 후 24시간 이내이며, 사용하지 않은 경우에만 환불 가능합니다.

구독 상품은 다음 결제일 전까지 해지할 수 있습니다. 이미 결제된 이번 달 구독료는 사용 여부에 따라 환불이 제한될 수 있습니다.

이미 사용한 쿠폰이나 다운로드가 완료된 상품은 환불이 제한될 수 있습니다.

환불 접수는 주문번호 확인 후 상담원이 처리합니다.

결제 오류나 중복 결제 문제는 결제 내역 확인이 필요하므로 상담원 연결이 필요합니다.
```

---

### 13-7. 서버 실행

```bash
uv run uvicorn app.main:app --reload --port 8000
```

정상 실행 후 아래 주소로 접속합니다.

```text
http://127.0.0.1:8000
http://127.0.0.1:8000/docs
http://127.0.0.1:8000/api/ai/health
```

---

### 13-8. VS Code Pylance import 오류 해결

VS Code에서 `fastapi`, `langchain`, `chromadb` import 오류가 보이면 Python 인터프리터가 잘못 잡힌 것입니다.

VS Code에서 다음 순서로 설정합니다.

```text
Ctrl + Shift + P
→ Python: Select Interpreter
→ .venv\Scripts\python.exe 선택
```

Windows 기준 경로 예시:

```text
ai-fastapi\.venv\Scripts\python.exe
```

macOS/Linux 기준 경로 예시:

```text
ai-fastapi/.venv/bin/python
```

---

## 14. 설치된 패키지 확인

현재 프로젝트 의존성 확인:

```bash
uv tree
```

특정 패키지 import 확인:

```bash
uv run python -c "import fastapi; print('fastapi ok')"
```

```bash
uv run python -c "from langchain_chroma import Chroma; print('chroma ok')"
```

```bash
uv run python -c "from langchain_groq import ChatGroq; print('groq ok')"
```

```bash
uv run python -c "from app.services.rag_service import ask_rag; print('rag service ok')"
```

```bash
uv run python -c "from app.vectorstore.chroma_store import count_document_chunks; print('chroma count ok')"
```

---

## 15. Chroma 데이터 초기화

embedding 모델이나 chunk 정책을 바꾼 경우에는 기존 Chroma 데이터를 삭제하고 다시 인덱싱하는 것이 좋습니다.

Windows CMD:

```bash
rmdir /s /q data\chroma
mkdir data\chroma
```

PowerShell:

```powershell
Remove-Item -Recurse -Force data\chroma
New-Item data\chroma -ItemType Directory
```

macOS/Linux:

```bash
rm -rf data/chroma
mkdir -p data/chroma
```

초기화 후 다시 문서 인덱싱을 실행합니다.

---

## 16. 중복 문서 인덱싱 정책

같은 `companyId`와 `documentId`로 문서를 다시 인덱싱하면 기존 chunk를 먼저 삭제한 뒤 새 chunk를 저장합니다.

처리 흐름:

```text
기존 company_id + document_id chunk 삭제
↓
새 문서 읽기
↓
chunk 분리
↓
Chroma 저장
```

이렇게 하는 이유:

```text
문서를 수정해서 다시 업로드했을 때
예전 chunk가 검색 결과에 남는 문제를 방지하기 위해서입니다.
```

---

## 17. company_id / document_id / chunk_id 관계

```text
company_id
= 회사 ID
= 고객사가 생성될 때 만들어짐
= 문서를 넣을 때마다 증가하지 않음

document_id
= 문서 ID
= 문서를 업로드할 때 생성됨

chunk_id
= 문서 조각 ID
= 문서를 chunk로 분리할 때 생성됨
```

예시:

```text
company_id = 1
├─ document_id = 10: 환불 정책
│  ├─ company_1_doc_10_chunk_0
│  └─ company_1_doc_10_chunk_1
│
├─ document_id = 11: 배송 정책
│  └─ company_1_doc_11_chunk_0
│
└─ document_id = 12: 이용약관
   └─ company_1_doc_12_chunk_0
```

다른 회사 문서는 분리됩니다.

```text
company_id = 2
├─ document_id = 20: 학원 수강료 환불 정책
│  └─ company_2_doc_20_chunk_0
```

RAG 검색 시 반드시 `company_id`로 필터링합니다.

```text
company_id = 1 질문
→ company_id = 1 문서만 검색

company_id = 2 질문
→ company_id = 2 문서만 검색
```

---

## 18. score와 confidence 의미

### score

```text
source score
= 검색된 chunk 하나의 유사도 참고값
= Chroma distance를 변환한 값
= 답변 신뢰도 그 자체가 아님
```

### confidence

```text
answer confidence
= 자동응답으로 보내도 되는지 판단하기 위한 종합 점수
= Intent confidence + 검색 결과 + source 개수 + retrieval score 기반
```

즉, `score`가 낮아도 답변이 틀렸다는 뜻은 아닙니다.

---

## 19. Git에 올리면 안 되는 파일

다음 파일과 폴더는 GitHub에 올리지 않습니다.

```text
.env
.env.local
.env.production
.venv/
data/
__pycache__/
*.pyc
```

다음 파일은 GitHub에 올립니다.

```text
.env.example
.gitignore
README.md
pyproject.toml
uv.lock
app/
tests/
```

실수로 `.env`가 Git에 올라가려 하면:

```bash
git rm --cached .env
```

실수로 `data/`가 Git에 올라가려 하면:

```bash
git rm -r --cached data
```

---

## 20. REST Client 테스트 파일

VS Code REST Client 확장을 사용하면 `tests/test_requests.http` 파일에서 바로 API를 테스트할 수 있습니다.

파일 예시:

```http
### Health Check
GET http://127.0.0.1:8000/api/ai/health


### Internal Test
GET http://127.0.0.1:8000/api/ai/internal-test


### Intent - 환불 정책 문의
POST http://127.0.0.1:8000/api/ai/intent/classify
Content-Type: application/json

{
  "companyId": 1,
  "message": "환불 가능한가요?"
}


### Intent - 실제 환불 요청
POST http://127.0.0.1:8000/api/ai/intent/classify
Content-Type: application/json

{
  "companyId": 1,
  "message": "환불해 주세요"
}


### Document Index - 환불 정책
POST http://127.0.0.1:8000/api/ai/documents/index
Content-Type: application/json

{
  "companyId": 1,
  "documentId": 10,
  "filePath": "./data/uploads/refund-policy.txt",
  "title": "환불 정책"
}


### RAG Search - 환불 가능 여부
POST http://127.0.0.1:8000/api/ai/rag/search
Content-Type: application/json

{
  "companyId": 1,
  "question": "환불 가능한가요?",
  "topK": 5
}


### RAG Ask - 환불 가능 여부
POST http://127.0.0.1:8000/api/ai/rag/ask
Content-Type: application/json

{
  "companyId": 1,
  "conversationId": 100,
  "question": "환불 가능한가요?",
  "topK": 5
}


### RAG Ask - 실제 환불 요청, 상담원 연결되어야 함
POST http://127.0.0.1:8000/api/ai/rag/ask
Content-Type: application/json

{
  "companyId": 1,
  "conversationId": 100,
  "question": "환불해 주세요",
  "topK": 5
}


### RAG Ask - 인사, 정적 응답이어야 함
POST http://127.0.0.1:8000/api/ai/rag/ask
Content-Type: application/json

{
  "companyId": 1,
  "conversationId": 100,
  "question": "안녕하세요",
  "topK": 5
}
```

---

## 21. 정상 clone 실행 흐름 요약

```text
git clone
↓
cd ai-fastapi
↓
uv sync
↓
.env.example을 .env로 복사
↓
.env에 API 키 입력
↓
data/uploads, data/chroma 생성
↓
테스트 문서 생성
↓
uv run uvicorn app.main:app --reload --port 8000
↓
문서 인덱싱
↓
RAG 검색
↓
RAG 답변 테스트
```

---

## 22. 향후 개발 예정

- Spring Boot에서 FastAPI 호출
- 상담 로그 저장
- 관리자 문서 업로드 연동
- SSE streaming 응답
- LangGraph Agent Workflow 전환
- Provider별 비용 기반 LLM routing
- 고객사별 모델 선택 정책
- 상담원 human-in-the-loop 기능