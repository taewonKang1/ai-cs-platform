package com.aics.backend.pii.client;

import com.aics.backend.pii.dto.PiiMaskingRequest;
import com.aics.backend.pii.dto.PiiMaskingResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.WebClient;

import java.time.Duration;

@Component
public class PiiMaskingClient {

    private final WebClient webClient;
    private final int timeoutSeconds;

    public PiiMaskingClient(WebClient.Builder webClientBuilder,
                            @Value("${pii.fastapi.base-url:http://localhost:8000}") String baseUrl,
                            @Value("${pii.fastapi.timeout-seconds:30}") int timeoutSeconds) {
        this.webClient = webClientBuilder.baseUrl(baseUrl).build();
        this.timeoutSeconds = timeoutSeconds;
    }

    public PiiMaskingResponse mask(PiiMaskingRequest request) {
        return webClient.post()
                .uri("/api/v1/pii/mask")
                .contentType(MediaType.APPLICATION_JSON)
                .accept(MediaType.APPLICATION_JSON)
                .bodyValue(request)
                .retrieve()
                .bodyToMono(PiiMaskingResponse.class)
                .block(Duration.ofSeconds(timeoutSeconds));
    }
}
