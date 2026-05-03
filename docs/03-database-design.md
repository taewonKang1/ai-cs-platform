# 03. Database Design

## 1. 문서 목적

이 문서는 `AI CS Platform`의 데이터베이스 설계를 정의한다.  
MVP에 필요한 핵심 테이블, 관계, 멀티테넌트 전략, 인덱스, 벡터 저장 전략, 확장 방향을 정리한다.

---

## 2. DB 선택

### 2.1 기본 DB

추천:

```text
PostgreSQL
```

이유:

- SaaS 멀티테넌트 구조에 적합
- JSONB, Index, Transaction 기능 우수
- pgvector 확장 가능
- Row Level Security 적용 가능
- 통계/집계/요금제 계산에 유리

### 2.2 Vector 저장소

단계별 선택:

```text
1단계: Chroma
2단계: PostgreSQL + pgvector
3단계: Qdrant
```

---

## 3. 핵심 설계 원칙

## 3.1 모든 주요 테이블에 company_id 포함

다음 테이블은 반드시 `company_id`를 가진다.

```text
users
documents
document_chunks
conversations
messages
intents
channel_accounts
api_keys
usage_logs
```

## 3.2 company_id 기반 접근 제어

모든 API는 다음 조건을 만족해야 한다.

```text
로그인 사용자 company_id == 조회/수정/삭제 대상 company_id
```

## 3.3 삭제는 soft delete 우선

상담, 문서, 사용자 데이터는 바로 삭제하지 않고 상태값으로 처리한다.

예:

```text
ACTIVE
DELETED
ARCHIVED
```

## 3.4 개인정보 최소 저장

고객 이름, 전화번호, 주소, 이메일 등은 필요한 경우에만 저장한다.  
상담 메시지 안의 개인정보는 추후 마스킹 대상으로 관리한다.

---

## 4. ERD 개요

```text
companies 1 ── N users
companies 1 ── N documents
companies 1 ── N conversations
companies 1 ── N intents
companies 1 ── N channel_accounts

documents 1 ── N document_chunks
conversations 1 ── N messages
users 1 ── N conversations as assigned_agent
```

---

## 5. 테이블 상세

## 5.1 companies

고객사 정보를 저장한다.

```sql
CREATE TABLE companies (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    plan VARCHAR(30) NOT NULL DEFAULT 'FREE',
    status VARCHAR(30) NOT NULL DEFAULT 'ACTIVE',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

상태:

```text
ACTIVE
SUSPENDED
DELETED
```

요금제:

```text
FREE
BASIC
PRO
ENTERPRISE
```

---

## 5.2 users

관리자/상담원 계정을 저장한다.

```sql
CREATE TABLE users (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    name VARCHAR(100) NOT NULL,
    role VARCHAR(30) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'ACTIVE',
    last_login_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(company_id, email)
);
```

역할:

```text
COMPANY_ADMIN
AGENT
VIEWER
```

인덱스:

```sql
CREATE INDEX idx_users_company_id ON users(company_id);
CREATE INDEX idx_users_email ON users(email);
```

---

## 5.3 documents

업로드 문서 메타데이터를 저장한다.

```sql
CREATE TABLE documents (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    title VARCHAR(255) NOT NULL,
    original_file_name VARCHAR(255),
    file_path TEXT,
    file_type VARCHAR(30),
    status VARCHAR(30) NOT NULL DEFAULT 'UPLOADED',
    chunk_count INT NOT NULL DEFAULT 0,
    indexed_at TIMESTAMP,
    created_by BIGINT REFERENCES users(id),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

상태:

```text
UPLOADED
INDEXING
READY
FAILED
DELETED
```

인덱스:

```sql
CREATE INDEX idx_documents_company_id ON documents(company_id);
CREATE INDEX idx_documents_status ON documents(status);
```

---

## 5.4 document_chunks

문서 chunk 정보를 저장한다.  
pgvector 사용 전에도 chunk metadata를 관계형 DB에 저장해두면 추적이 쉽다.

```sql
CREATE TABLE document_chunks (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    document_id BIGINT NOT NULL REFERENCES documents(id),
    chunk_index INT NOT NULL,
    content TEXT NOT NULL,
    token_count INT,
    vector_store VARCHAR(30) DEFAULT 'CHROMA',
    vector_id VARCHAR(255),
    metadata JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

인덱스:

```sql
CREATE INDEX idx_document_chunks_company_id ON document_chunks(company_id);
CREATE INDEX idx_document_chunks_document_id ON document_chunks(document_id);
CREATE INDEX idx_document_chunks_metadata ON document_chunks USING GIN(metadata);
```

---

## 5.5 conversations

상담방 정보를 저장한다.

```sql
CREATE TABLE conversations (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    channel VARCHAR(30) NOT NULL,
    external_conversation_id VARCHAR(255),
    customer_id VARCHAR(255),
    customer_name VARCHAR(100),
    status VARCHAR(30) NOT NULL DEFAULT 'OPEN',
    assigned_agent_id BIGINT REFERENCES users(id),
    last_message_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

채널:

```text
WEB
KAKAO
EMAIL
NAVER_TALKTALK
INSTAGRAM
```

상태:

```text
OPEN
AI_HANDLING
WAITING_AGENT
AGENT_ASSIGNED
RESOLVED
CLOSED
```

인덱스:

```sql
CREATE INDEX idx_conversations_company_id ON conversations(company_id);
CREATE INDEX idx_conversations_status ON conversations(status);
CREATE INDEX idx_conversations_last_message_at ON conversations(last_message_at DESC);
CREATE INDEX idx_conversations_company_status ON conversations(company_id, status);
```

---

## 5.6 messages

상담 메시지를 저장한다.

```sql
CREATE TABLE messages (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    conversation_id BIGINT NOT NULL REFERENCES conversations(id),
    sender_type VARCHAR(30) NOT NULL,
    sender_id BIGINT,
    content TEXT NOT NULL,
    message_type VARCHAR(30) NOT NULL DEFAULT 'TEXT',
    ai_generated BOOLEAN NOT NULL DEFAULT FALSE,
    ai_confidence NUMERIC(5,4),
    intent_name VARCHAR(100),
    metadata JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

sender_type:

```text
CUSTOMER
AI
AGENT
SYSTEM
```

message_type:

```text
TEXT
IMAGE
FILE
SYSTEM
```

인덱스:

```sql
CREATE INDEX idx_messages_company_id ON messages(company_id);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_created_at ON messages(created_at);
```

---

## 5.7 intents

회사별 Intent 목록을 저장한다.

```sql
CREATE TABLE intents (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    name VARCHAR(100) NOT NULL,
    display_name VARCHAR(100),
    description TEXT,
    handling_type VARCHAR(50) NOT NULL,
    priority INT NOT NULL DEFAULT 0,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(company_id, name)
);
```

handling_type:

```text
RAG
API_CALL
HUMAN_HANDOFF
STATIC_RESPONSE
UNKNOWN
```

---

## 5.8 intent_examples

Intent 학습/분류 예시 문장을 저장한다.

```sql
CREATE TABLE intent_examples (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    intent_id BIGINT NOT NULL REFERENCES intents(id),
    example_text TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

---

## 5.9 channel_accounts

외부 채널 연동 정보를 저장한다.

```sql
CREATE TABLE channel_accounts (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    channel VARCHAR(30) NOT NULL,
    channel_name VARCHAR(100),
    external_channel_id VARCHAR(255),
    access_token TEXT,
    refresh_token TEXT,
    webhook_secret VARCHAR(255),
    status VARCHAR(30) NOT NULL DEFAULT 'ACTIVE',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

주의:

- access_token은 암호화 저장이 필요하다.
- MVP에서는 웹채팅만 사용하므로 token 저장은 후순위다.

---

## 5.10 widget_keys

고객사 위젯 인증 키를 저장한다.

```sql
CREATE TABLE widget_keys (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    widget_key VARCHAR(255) NOT NULL UNIQUE,
    allowed_domains JSONB,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

allowed_domains 예:

```json
["https://example.com", "https://www.example.com"]
```

---

## 5.11 ai_answer_logs

AI 답변 기록과 검색 근거를 저장한다.

```sql
CREATE TABLE ai_answer_logs (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    conversation_id BIGINT REFERENCES conversations(id),
    message_id BIGINT REFERENCES messages(id),
    user_question TEXT NOT NULL,
    generated_answer TEXT,
    intent_name VARCHAR(100),
    confidence NUMERIC(5,4),
    model_name VARCHAR(100),
    prompt_tokens INT,
    completion_tokens INT,
    latency_ms INT,
    retrieved_chunks JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

용도:

- 답변 품질 분석
- 비용 추적
- RAG 디버깅
- 상담원 검수

---

## 5.12 usage_logs

과금/사용량 집계를 위한 로그다.

```sql
CREATE TABLE usage_logs (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    usage_type VARCHAR(50) NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    metadata JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

usage_type:

```text
MESSAGE
AI_ANSWER
DOCUMENT_UPLOAD
TOKEN
STORAGE
```

---

## 6. pgvector 확장 설계

MVP 이후 pgvector를 사용할 경우:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

예시 테이블:

```sql
CREATE TABLE document_embeddings (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    document_id BIGINT NOT NULL REFERENCES documents(id),
    chunk_id BIGINT NOT NULL REFERENCES document_chunks(id),
    content TEXT NOT NULL,
    embedding vector(1536),
    metadata JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

인덱스 예:

```sql
CREATE INDEX idx_document_embeddings_company_id
ON document_embeddings(company_id);

CREATE INDEX idx_document_embeddings_embedding
ON document_embeddings
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

검색 시 반드시 company_id 필터를 적용한다.

```sql
SELECT *
FROM document_embeddings
WHERE company_id = :companyId
ORDER BY embedding <=> :queryEmbedding
LIMIT 5;
```

---

## 7. Qdrant 사용 시 payload 설계

Qdrant point payload:

```json
{
  "company_id": 1,
  "document_id": 10,
  "chunk_id": 100,
  "document_title": "환불 정책",
  "source": "refund_policy.pdf",
  "created_at": "2026-05-04T00:00:00"
}
```

검색 filter:

```json
{
  "must": [
    {
      "key": "company_id",
      "match": {
        "value": 1
      }
    }
  ]
}
```

company_id payload index를 생성해야 검색 효율이 좋아진다.

---

## 8. Row Level Security 고려

PostgreSQL RLS는 DB 레벨에서 회사별 데이터 접근을 제한하는 추가 방어 계층이다.

MVP에서는 애플리케이션 레벨 company_id 검증으로 시작한다.  
실서비스 준비 단계에서 RLS 도입을 검토한다.

예시:

```sql
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;

CREATE POLICY company_conversation_policy
ON conversations
USING (company_id = current_setting('app.current_company_id')::BIGINT);
```

---

## 9. 데이터 보관 정책

초기 정책:

```text
상담 메시지: 무기한 또는 고객사 설정
AI 로그: 90일~180일
업로드 문서: 고객사 삭제 전까지
사용량 로그: 과금 목적상 최소 1년
```

추후 개인정보보호 정책에 따라 조정한다.

---

## 10. 마이그레이션 전략

추천 도구:

```text
Flyway 또는 Liquibase
```

원칙:

- DB 변경은 SQL migration 파일로 관리
- 운영 DB 직접 수정 금지
- index 추가/삭제도 migration으로 관리
- seed data는 별도 migration 또는 bootstrap으로 관리

---

## 11. 초기 Seed Data

기본 Intent:

```sql
INSERT INTO intents (company_id, name, display_name, description, handling_type)
VALUES
(1, 'FAQ_QUESTION', '일반 문의', 'FAQ 또는 정책 문서 기반 질문', 'RAG'),
(1, 'REFUND_POLICY', '환불 정책 문의', '환불 가능 조건이나 기간 문의', 'RAG'),
(1, 'REFUND_REQUEST', '환불 요청', '실제 환불 처리를 요청하는 문의', 'HUMAN_HANDOFF'),
(1, 'DELIVERY_TRACKING', '배송 조회', '배송 상태 또는 도착일 문의', 'API_CALL'),
(1, 'PAYMENT_ISSUE', '결제 문제', '결제 실패, 중복 결제 등 문의', 'HUMAN_HANDOFF'),
(1, 'LOGIN_ISSUE', '로그인 문제', '로그인 또는 계정 접속 문제', 'HUMAN_HANDOFF'),
(1, 'HUMAN_HANDOFF', '상담원 연결', '상담원 연결 요청', 'HUMAN_HANDOFF'),
(1, 'UNKNOWN', '의도 불명확', '의도 분류 실패', 'HUMAN_HANDOFF');
```

실제 구현에서는 회사 생성 시 기본 Intent를 복사 생성한다.

---

## 12. 주의할 위험

### 12.1 company_id 누락

가장 위험한 문제다.

위험:

```text
A 회사 문서가 B 회사 답변에 사용됨
A 회사 상담원이 B 회사 상담을 봄
```

대응:

```text
DB schema에 company_id 포함
Repository query에서 company_id 조건 필수
Service에서 권한 검증
Vector search에서 company_id filter 필수
테스트 코드 작성
```

### 12.2 object id 조작

예:

```text
/api/conversations/1
/api/conversations/2
```

사용자가 ID만 바꿔 타 회사 데이터를 볼 수 있으면 안 된다.

대응:

```text
conversation_id + company_id 동시 조회
없으면 404 또는 403
```

### 12.3 로그에 개인정보 저장

AI 로그에는 원문 메시지가 저장될 수 있다.

대응:

```text
개인정보 마스킹
보관 기간 제한
관리자 접근 제한
```

---

## 13. 참고 자료

- PostgreSQL Row Security: https://www.postgresql.org/docs/current/ddl-rowsecurity.html
- pgvector: https://github.com/pgvector/pgvector
- Qdrant Payload: https://qdrant.tech/documentation/manage-data/payload/
- Qdrant Filtering: https://qdrant.tech/documentation/search/filtering/
- OWASP BOLA: https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/
