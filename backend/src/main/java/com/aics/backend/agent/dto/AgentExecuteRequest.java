package com.aics.backend.agent.dto;

import java.util.Map;

public record AgentExecuteRequest(
        String traceId,
        String tenantId,
        String conversationId,
        String maskedMessage,
        Map<String, Boolean> featureFlags
) {
}