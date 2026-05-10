package com.aics.backend.agent.dto;

import java.util.List;
import java.util.Map;

public record AgentExecuteResponse(
        String traceId,
        String intent,
        String riskLevel,
        String priority,
        boolean answerAllowed,
        boolean handoffRequired,
        String reply,
        List<Map<String, Object>> evidence,
        List<Map<String, Object>> toolPlan,
        Map<String, Object> usage
) {
}