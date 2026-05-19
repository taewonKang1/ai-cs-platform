# Agent Runtime Operational Brief

## 1. Real-time Agent Flow

```text
AgentExecuteRequest
  -> PII Guard
  -> TriageAgent
  -> ToolPlanAgent
  -> RAGAgent
       -> QueryRewrite
       -> HybridRetriever(Vector + BM25)
       -> RRF Fusion
       -> EvidenceReranker
       -> RetrievalGrader
       -> ContextBuilder
       -> LLM answer generation
  -> EvidenceValidationAgent
  -> CompensationPolicyAgent(optional)
  -> HandoffSummaryAgent(if needed)
  -> AgentExecuteResponse
  -> TraceRecorder(JSONL)
```

The runtime does not execute write actions. It returns `toolPlan` items with
`execution_owner=spring_boot_tool_gateway`, `policy_guard_required=true`, and an
`idempotency_key`. Spring Boot must run approval/policy guard and execute tools.

## 2. LLM Call Principle

The runtime uses OpenAI Responses API through `OpenAIClient`.

- Triage uses `generate_json()` with strict JSON schema.
- Compensation can use `generate_json()` when an LLM client is attached, then falls back to deterministic policy.
- RAG answer generation uses plain text generation after retrieval grading says generation is allowed.
- Evidence validation is deterministic first, because it is a safety gate. An optional LLM review path can use strict JSON schema, but it cannot loosen deterministic blocker decisions.

Model tiers are internal only:

| Tier | Default model | Usage |
|---|---|---|
| `fast_low_cost` | `gpt-5.4-nano` | Triage and cheap classification |
| `balanced` | `gpt-5.4-mini` | General RAG answer |
| `premium_reasoning` | `gpt-5.5` | High-risk policy reasoning |
| `batch_low_cost` | `gpt-5.4-nano` | Offline batch agents |

## 3. Observability

Trace events are written to `logs/agent_traces.jsonl` by default.

Each summary event includes:

- `trace_id`
- `tenant_id`
- `route`
- `latency_ms`
- `evidence_score`
- `handoff_required`
- `handoff_reason`
- `model_tier`
- `token_usage`

## 4. Goldset Evaluation

Generate a 300-row synthetic goldset:

```bash
uv run python scripts/generate_goldset.py --count 300
```

Evaluate:

```bash
uv run python scripts/evaluate_goldset.py --summary-only
```

Metrics:

- `retrieval_precision`: expected policy document retrieved
- `groundedness`: answer contains expected key facts
- `handoff_precision`: handoff decision matches gold label

## 5. Batch Agents

Implemented batch components:

- Knowledge Gap Agent
- FAQ Candidate Agent
- Duplicate Knowledge Agent
- Conversation Learning Agent
- Goldset Offline Evaluation

All candidates require admin approval before knowledge publication.

## 6. Safety

Fail-closed behavior:

- Unmasked PII in `masked_message` -> no LLM call, safe handoff
- Vector DB failure -> RAG unavailable, safe handoff
- LLM failure -> safe handoff
- Weak/ambiguous evidence -> block or caution through validation issues
- Tool execution -> never performed by Agent Runtime

## 7. Remaining Production Work

1. Spring Boot Tool Gateway execution endpoint must consume `toolPlan`.
2. Admin UI should approve FAQ/policy documents and call indexing API.
3. OpenAI embedding provider should replace deterministic local embeddings.
4. Trace JSONL should be shipped to Langfuse/OpenTelemetry/ELK.
5. Goldset should be replaced with 300-500 real tenant questions.
6. PII service health should be reported to runtime/backend health checks.
7. Backend edits outside `agent-runtime` are required to complete server-side tool execution.
