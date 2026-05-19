# AI CS Platform - Advanced RAG Architecture Guide

---

# 1. 전체 구조 개요

```text
┌────────────────────────────────────────────┐
│                USER INPUT                  │
│   고객 질문 / 이미지 / PDF / 스크린샷       │
└────────────────────────────────────────────┘
                      │
                      ▼
┌────────────────────────────────────────────┐
│          PII MASKING / NLP FILTER          │
│ 주민번호 / 전화번호 / 이메일 마스킹 처리     │
└────────────────────────────────────────────┘
                      │
                      ▼
┌────────────────────────────────────────────┐
│              INTENT ANALYZER               │
│ 환불 / 배송 / 결제 / 불만 / 강성민원 분류    │
└────────────────────────────────────────────┘
                      │
          ┌───────────┼───────────┐
          ▼                       ▼
┌──────────────────┐   ┌────────────────────┐
│   SIMPLE QUERY   │   │   COMPLEX QUERY    │
│ 정책 조회 수준    │   │ DB/API 필요 질문    │
└──────────────────┘   └────────────────────┘
          │                       │
          ▼                       ▼
  HYBRID RAG                AGENTIC RAG
          │                       │
          └───────────┬───────────┘
                      ▼
┌────────────────────────────────────────────┐
│           RETRIEVAL GRADER (CRAG)          │
│ 검색 문서 품질 평가 / 최신성 검증           │
└────────────────────────────────────────────┘
                      │
       ┌──────────────┼──────────────┐
       ▼                              ▼
 충분히 신뢰 가능                 검색 실패 / 애매
       │                              │
       ▼                              ▼
   LLM ANSWER                  재검색 / 웹검색
                                      │
                                      ▼
                              관리자 이관 가능
                                      │
                                      ▼
┌────────────────────────────────────────────┐
│             FINAL RESPONSE                  │
│ 근거 기반 답변 + 정책 출처 제공             │
└────────────────────────────────────────────┘
```

---

# 2. Hybrid RAG

## 개념

벡터 검색(Dense Search)과 키워드 검색(BM25)을 함께 사용하는 구조.

## 핵심 기술

| 기술 | 설명 |
|---|---|
| Embedding | 문장을 벡터로 변환 |
| Vector DB | 의미 기반 검색 |
| BM25 | 키워드 기반 검색 |
| RRF | 검색 결과 융합 |

## 장점

- 의미 기반 검색 가능
- 상품명/주문번호 정확 검색 가능
- 실서비스 CS에 매우 적합

---

# 3. GraphRAG

## 개념

문서를 단순 텍스트가 아니라 관계 그래프로 변환하여 검색.

## 특징

- 관계 추론 가능
- 정책 연결 이해 가능
- 상담 이력 분석 강력

## 장점

| 장점 | 설명 |
|---|---|
| 관계 기반 추론 | 복합 정책 이해 |
| 고객 히스토리 연결 | 이전 상담 연결 가능 |
| 지식 연결성 강화 | 단순 chunk 한계 극복 |

---

# 4. Agentic RAG

## 개념

에이전트가 상황에 따라 여러 도구를 선택해 검색 및 추론 수행.

## 핵심

단순 검색이 아니라 “계획”을 세움.

예시:

```text
환불 질문
→ 정책 검색 필요
→ 고객 등급 확인 필요
→ 주문 상태 확인 필요
→ 최종 판단
```

## 장점

| 장점 | 설명 |
|---|---|
| 동적 처리 | 상황별 도구 선택 |
| DB 연동 가능 | 주문/결제 조회 가능 |
| 고급 추론 가능 | 조건 기반 판단 가능 |

---

# 5. Corrective RAG (CRAG)

## 개념

검색 결과를 신뢰하기 전에 평가하는 구조.

## 목적

RAG 최대 문제인 “잘못된 문서 기반 환각” 방지.

## 평가 기준 예시

| 평가 요소 | 설명 |
|---|---|
| 관련성 | 질문과 관련 있는가 |
| 최신성 | 최신 정책인가 |
| 신뢰성 | 공식 문서인가 |
| 충분성 | 답변 가능한 정보인가 |

---

# 6. Multimodal RAG

## 개념

텍스트 외 이미지/PDF/표/스크린샷까지 처리하는 RAG.

## 활용 사례

| 입력 | 처리 |
|---|---|
| 오류 캡처 | 에러 분석 |
| 영수증 이미지 | 결제 확인 |
| PDF 약관 | 정책 검색 |
| 배송 사진 | 파손 판별 |

---

# 7. 최종 추천 아키텍처

## 1단계 MVP

```text
PII Masking
→ Intent Classification
→ Hybrid RAG
→ Retrieval Grader
→ LLM Response
```

## 2단계

```text
+ SQL/API Tool Integration
+ Agent Routing
```

## 3단계

```text
+ GraphRAG
+ Customer Relationship Memory
+ Policy Dependency Graph
```

## 4단계

```text
+ Multimodal RAG
+ Image/PDF Understanding
+ OCR Pipeline
```

---

# 8. 추천 기술 스택

| 영역 | 추천 |
|---|---|
| Backend | FastAPI + Spring Boot |
| Vector DB | Chroma / Qdrant / Weaviate |
| Embedding | BGE-M3 / OpenAI |
| BM25 | Elasticsearch / OpenSearch |
| Graph DB | Neo4j |
| Agent Framework | LangGraph |
| OCR | PaddleOCR / Tesseract |
| Multimodal | Gemini / GPT-4o |
| Reranker | bge-reranker |
| Monitoring | Langfuse |

---

# 9. 가장 현실적인 초기 구조

```text
[고객 질문]

→ PII 마스킹
→ Intent 분류
→ Hybrid Search
→ Retrieval Grading
→ LLM 응답
→ Grounding Check
→ 답변 반환
```

---

# 10. 결론

초기 MVP 기준 가장 현실적인 조합:

- Hybrid RAG
- CRAG
- Intent Agent
- PII Masking

중장기 확장:

- Agentic RAG
- GraphRAG
- Multimodal RAG
