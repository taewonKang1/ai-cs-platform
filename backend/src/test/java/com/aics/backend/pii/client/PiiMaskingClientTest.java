package com.aics.backend.pii.client;

import com.aics.backend.pii.dto.PiiCustomPatternDto;
import com.aics.backend.pii.dto.PiiMaskingRequest;
import com.aics.backend.pii.dto.PiiMaskingResponse;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.web.reactive.function.client.WebClient;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicReference;

import static org.assertj.core.api.Assertions.assertThat;

class PiiMaskingClientTest {

    private HttpServer server;

    @AfterEach
    void tearDown() {
        if (server != null) {
            server.stop(0);
        }
    }

    @Test
    void callsPiiServiceMaskRouteWithExpectedJsonContract() throws IOException {
        AtomicReference<String> path = new AtomicReference<>();
        AtomicReference<String> requestBody = new AtomicReference<>();

        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/api/v1/pii/mask", exchange -> handleMask(exchange, path, requestBody));
        server.start();

        String baseUrl = "http://127.0.0.1:" + server.getAddress().getPort();
        PiiMaskingClient client = new PiiMaskingClient(WebClient.builder(), baseUrl, 5);
        PiiMaskingRequest request = new PiiMaskingRequest(
                "mask_001",
                "test_tenant",
                "연락처는 010-1234-5678입니다.",
                "ko",
                List.of(new PiiCustomPatternDto("ORDER_ID", "[A-Z0-9]{8}-[0-9]{4}")),
                Map.of("mask_phone", true, "mask_name", true)
        );

        PiiMaskingResponse response = client.mask(request);

        assertThat(path.get()).isEqualTo("/api/v1/pii/mask");
        assertThat(requestBody.get())
                .contains("\"trace_id\":\"mask_001\"")
                .contains("\"tenant_id\":\"test_tenant\"")
                .contains("\"custom_patterns\"")
                .contains("\"entity_type\":\"ORDER_ID\"")
                .contains("\"options\"")
                .doesNotContain("traceId")
                .doesNotContain("tenantId");
        assertThat(response.traceId()).isEqualTo("mask_001");
        assertThat(response.maskedText()).contains("[PHONE_1]");
        assertThat(response.hasPii()).isTrue();
        assertThat(response.failedClosed()).isFalse();
        assertThat(response.entities()).hasSize(1);
        assertThat(response.entities().getFirst().start()).isEqualTo(5);
    }

    private void handleMask(HttpExchange exchange,
                            AtomicReference<String> path,
                            AtomicReference<String> requestBody) throws IOException {
        path.set(exchange.getRequestURI().getPath());
        requestBody.set(new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8));
        byte[] response = """
                {
                  "trace_id": "mask_001",
                  "masked_text": "연락처는 [PHONE_1]입니다.",
                  "has_pii": true,
                  "risk_level": "high",
                  "entities": [
                    {
                      "type": "PHONE",
                      "value": "010-1234-5678",
                      "mask": "[PHONE_1]",
                      "start": 5,
                      "end": 18,
                      "confidence": 0.99,
                      "detector": "regex",
                      "stage": "stage1_strong_pattern",
                      "reason": "accepted_for_masking"
                    }
                  ],
                  "failed_closed": false,
                  "residual_entities": []
                }
                """.getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().add("Content-Type", "application/json");
        exchange.sendResponseHeaders(200, response.length);
        exchange.getResponseBody().write(response);
        exchange.close();
    }
}
