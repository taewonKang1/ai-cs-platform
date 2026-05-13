package com.aics.backend.agent.service;

import com.aics.backend.agent.client.AgentRuntimeClient;
import com.aics.backend.agent.dto.AgentExecuteRequest;
import com.aics.backend.agent.dto.AgentExecuteResponse;
import com.aics.backend.ai.dto.AiRagAskResponse;
import com.aics.backend.ai.dto.AiSourceChunk;
import com.aics.backend.ai.service.AiService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Service
public class AgentExecutionService {

    private static final String AGENT_SAFE_HANDOFF_REPLY = "정확한 확인을 위해 상담원에게 연결하겠습니다.";

    private final AgentRuntimeClient agentRuntimeClient;
    private final AiService aiService;
    private final String answerProvider;
    private final Long aiFastApiCompanyId;

    public AgentExecutionService(AgentRuntimeClient agentRuntimeClient,
                                 AiService aiService,
                                 @Value("${aics.ai.answer-provider:fastapi}") String answerProvider,
                                 @Value("${aics.ai.fastapi-company-id:1}") Long aiFastApiCompanyId) {
        this.agentRuntimeClient = agentRuntimeClient;
        this.aiService = aiService;
        this.answerProvider = answerProvider;
        this.aiFastApiCompanyId = aiFastApiCompanyId;
    }

    public AgentExecuteResponse execute(String traceId, UUID tenantId, UUID conversationId, String maskedMessage) {
        if ("fastapi".equalsIgnoreCase(answerProvider) || "ai-fastapi".equalsIgnoreCase(answerProvider)) {
            return executeWithAiFastApi(traceId, maskedMessage);
        }

        Map<String, Boolean> featureFlags = Map.of(
                "rag_answer", true,
                "handoff_summary", true,
                "compensation_agent", false
        );

        AgentExecuteRequest request = new AgentExecuteRequest(
                traceId, tenantId.toString(), conversationId.toString(), maskedMessage, featureFlags
        );

        return agentRuntimeClient.execute(request);
    }

    private AgentExecuteResponse executeWithAiFastApi(String traceId, String maskedMessage) {
        AiRagAskResponse aiResponse = aiService.ask(
                aiFastApiCompanyId,
                null,
                maskedMessage
        );

        boolean handoffRequired = "HUMAN_HANDOFF".equalsIgnoreCase(aiResponse.handlingType());
        String reply = aiResponse.answer() == null || aiResponse.answer().isBlank()
                ? AGENT_SAFE_HANDOFF_REPLY
                : aiResponse.answer();

        return new AgentExecuteResponse(
                traceId,
                aiResponse.intentName(),
                confidenceToRiskLevel(aiResponse.confidence()),
                handoffRequired ? "HIGH" : "MEDIUM",
                !handoffRequired,
                handoffRequired,
                reply,
                toEvidence(aiResponse.sources()),
                List.of(Map.of(
                        "tool", "ai-fastapi.rag.ask",
                        "company_id", aiFastApiCompanyId,
                        "handling_type", aiResponse.handlingType()
                )),
                toUsage(aiResponse)
        );
    }

    public AgentExecuteResponse executeSafely(String traceId, UUID tenantId, UUID conversationId, String maskedMessage) {
        try {
            return execute(traceId, tenantId, conversationId, maskedMessage);
        } catch (RuntimeException e) {
            return new AgentExecuteResponse(
                    traceId,
                    fallbackIntent(),
                    "MEDIUM",
                    "HIGH",
                    false,
                    true,
                    AGENT_SAFE_HANDOFF_REPLY,
                    List.of(),
                    List.of(),
                    Map.of(
                            "answer_provider", answerProvider,
                            "fallback_reason", fallbackReason()
                    )
            );
        }
    }

    private String fallbackIntent() {
        if ("fastapi".equalsIgnoreCase(answerProvider) || "ai-fastapi".equalsIgnoreCase(answerProvider)) {
            return "AI_FASTAPI_UNAVAILABLE";
        }
        return "AGENT_RUNTIME_UNAVAILABLE";
    }

    private String fallbackReason() {
        if ("fastapi".equalsIgnoreCase(answerProvider) || "ai-fastapi".equalsIgnoreCase(answerProvider)) {
            return "ai_fastapi_unavailable";
        }
        return "agent_runtime_unavailable";
    }

    private String confidenceToRiskLevel(Double confidence) {
        if (confidence == null) {
            return "MEDIUM";
        }
        if (confidence < 0.45) {
            return "HIGH";
        }
        if (confidence < 0.75) {
            return "MEDIUM";
        }
        return "LOW";
    }

    private List<Map<String, Object>> toEvidence(List<AiSourceChunk> sources) {
        if (sources == null) {
            return List.of();
        }
        return sources.stream()
                .map(source -> {
                    Map<String, Object> item = new LinkedHashMap<>();
                    putIfNotNull(item, "document_id", source.documentId());
                    putIfNotNull(item, "chunk_id", source.chunkId());
                    putIfNotNull(item, "title", source.title());
                    putIfNotNull(item, "score", source.score());
                    return item;
                })
                .toList();
    }

    private Map<String, Object> toUsage(AiRagAskResponse response) {
        Map<String, Object> usage = new LinkedHashMap<>();
        usage.put("provider", "ai-fastapi");
        putIfNotNull(usage, "handling_type", response.handlingType());
        putIfNotNull(usage, "confidence", response.confidence());
        putIfNotNull(usage, "llm_provider", response.llmProvider());
        putIfNotNull(usage, "llm_model", response.llmModel());
        usage.put("answer_provider", answerProvider);
        return usage;
    }

    private void putIfNotNull(Map<String, Object> target, String key, Object value) {
        if (value != null) {
            target.put(key, value);
        }
    }
}
