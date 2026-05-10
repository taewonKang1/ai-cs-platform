package com.aics.backend.agent.service;

import com.aics.backend.agent.client.AgentRuntimeClient;
import com.aics.backend.agent.dto.AgentExecuteRequest;
import com.aics.backend.agent.dto.AgentExecuteResponse;
import org.springframework.stereotype.Service;

import java.util.Map;

@Service
public class AgentExecutionService {

    private final AgentRuntimeClient agentRuntimeClient;

    public AgentExecutionService(AgentRuntimeClient agentRuntimeClient) {
        this.agentRuntimeClient = agentRuntimeClient;
    }

    public AgentExecuteResponse execute(String traceId, String tenantId, String conversationId, String maskedMessage) {
        Map<String, Boolean> featureFlags = Map.of(
                "rag_answer", true,
                "handoff_summary", true,
                "compensation_agent", false
        );

        AgentExecuteRequest request = new AgentExecuteRequest(
                traceId, tenantId, conversationId, maskedMessage, featureFlags
        );

        return agentRuntimeClient.execute(request);
    }
}