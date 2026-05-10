package com.aics.backend.agent.client;

import com.aics.backend.agent.dto.AgentExecuteRequest;
import com.aics.backend.agent.dto.AgentExecuteResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.WebClient;

import java.time.Duration;

@Component
public class AgentRuntimeClient {

    private final WebClient webClient;
    private final int timeoutSeconds;

    public AgentRuntimeClient(WebClient.Builder webClientBuilder,
                              @Value("${agent.runtime.base-url:http://localhost:8002}") String baseUrl,
                              @Value("${agent.runtime.timeout-seconds:60}") int timeoutSeconds) {
        this.webClient = webClientBuilder.baseUrl(baseUrl).build();
        this.timeoutSeconds = timeoutSeconds;
    }

    public AgentExecuteResponse execute(AgentExecuteRequest request) {
        return webClient.post()
                .uri("/agent/execute")
                .bodyValue(request)
                .retrieve()
                .bodyToMono(AgentExecuteResponse.class)
                .block(Duration.ofSeconds(timeoutSeconds));
    }
}