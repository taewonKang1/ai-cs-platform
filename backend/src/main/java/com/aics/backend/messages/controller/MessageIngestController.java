package com.aics.backend.messages.controller;

import com.aics.backend.agent.service.AgentExecutionService;
import com.aics.backend.apikey.service.ApiKeyService;
import com.aics.backend.conversation.entity.Conversation;
import com.aics.backend.conversation.entity.ConversationMessage;
import com.aics.backend.conversation.service.ConversationService;
import com.aics.backend.global.ratelimit.RateLimitExceededException;
import com.aics.backend.global.ratelimit.RateLimitResult;
import com.aics.backend.global.ratelimit.RateLimitService;
import com.aics.backend.global.response.ApiResponse;
import com.aics.backend.pii.dto.PiiCustomPatternDto;
import com.aics.backend.pii.dto.PiiMaskingResponse;
import com.aics.backend.pii.service.PiiService;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/messages")
public class MessageIngestController {

    private static final String PII_SAFE_HANDOFF_REPLY = "개인정보 보호 확인이 필요해 상담원에게 연결하겠습니다.";

    private final ApiKeyService apiKeyService;
    private final RateLimitService rateLimitService;
    private final PiiService piiService;
    private final ConversationService conversationService;
    private final AgentExecutionService agentExecutionService;

    public MessageIngestController(ApiKeyService apiKeyService, RateLimitService rateLimitService, PiiService piiService,
                                   ConversationService conversationService, AgentExecutionService agentExecutionService) {
        this.apiKeyService = apiKeyService;
        this.rateLimitService = rateLimitService;
        this.piiService = piiService;
        this.conversationService = conversationService;
        this.agentExecutionService = agentExecutionService;
    }

    @PostMapping("/ingest")
    public ApiResponse<MessageIngestResponse> ingest(@RequestBody MessageIngestRequest request) {
        String traceId = "trace_" + System.currentTimeMillis();

        if (request.apiKey() == null || request.apiKey().isBlank()) {
            return ApiResponse.error("Invalid API Key");
        }
        if (request.tenantId() == null || request.tenantId().isBlank()) {
            return ApiResponse.error("Invalid tenant_id");
        }

        UUID tenantId;
        try {
            tenantId = UUID.fromString(request.tenantId());
        } catch (IllegalArgumentException e) {
            return ApiResponse.error("Invalid tenant_id");
        }

        RateLimitResult rateLimit = rateLimitService.consumeMessageIngest(
                "api-key:" + tenantId + ":" + apiKeyService.fingerprintApiKey(request.apiKey())
        );
        if (!rateLimit.allowed()) {
            throw new RateLimitExceededException("Message ingest rate limit exceeded", rateLimit);
        }

        // Validate API Key
        var apiKeyOpt = apiKeyService.validateApiKey(tenantId, request.apiKey());
        if (apiKeyOpt.isEmpty()) {
            return ApiResponse.error("Invalid API Key");
        }

        // Create or get conversation
        Conversation conversation = conversationService.createConversation(
                tenantId, request.channel(), request.conversationId(), request.customerId()
        );

        // PII Masking
        PiiMaskingResponse piiResponse;
        try {
            piiResponse = piiService.maskText(
                    traceId,
                    tenantId,
                    request.message().text(),
                    request.customPatterns(),
                    request.options()
            );
        } catch (RuntimeException e) {
            conversationService.handoff(conversation.getId(), "system");
            return ApiResponse.success(new MessageIngestResponse(
                    true,
                    traceId,
                    conversation.getId().toString(),
                    "HANDOFF",
                    new Reply("SAFE_HANDOFF", PII_SAFE_HANDOFF_REPLY)
            ));
        }

        // Save message
        ConversationMessage message = conversationService.saveMessage(
                conversation.getId(),
                ConversationMessage.SenderType.CUSTOMER,
                request.message().text(),
                piiResponse.maskedText(),
                piiResponse.hasPii(),
                piiResponse.entities().size(),
                false
        );

        if (piiResponse.failedClosed()) {
            conversationService.handoff(conversation.getId(), "system");
            return ApiResponse.success(new MessageIngestResponse(
                    true,
                    traceId,
                    conversation.getId().toString(),
                    "HANDOFF",
                    new Reply("SAFE_HANDOFF", PII_SAFE_HANDOFF_REPLY)
            ));
        }

        if (conversation.getStatus() == Conversation.ConversationStatus.HANDOFF) {
            return ApiResponse.success(new MessageIngestResponse(
                    true,
                    traceId,
                    conversation.getId().toString(),
                    "HANDOFF",
                    new Reply("HUMAN_AGENT_PENDING", "상담원이 대화를 확인 중입니다.")
            ));
        }

        // Execute Agent
        var agentResponse = agentExecutionService.executeSafely(
                traceId,
                tenantId,
                conversation.getId(),
                piiResponse.maskedText()
        );

        if (agentResponse.handoffRequired()) {
            conversationService.handoff(conversation.getId(), "system");
        }

        // Save AI response
        ConversationMessage aiMessage = conversationService.saveMessage(
                conversation.getId(),
                ConversationMessage.SenderType.AI,
                agentResponse.reply(),
                agentResponse.reply(),
                false,
                0,
                true
        );

        MessageIngestResponse response = new MessageIngestResponse(
                true,
                traceId,
                conversation.getId().toString(),
                agentResponse.handoffRequired() ? "HANDOFF" : "PROCESSING",
                new Reply(agentResponse.handoffRequired() ? "SAFE_HANDOFF" : "AI_MESSAGE", agentResponse.reply())
        );

        return ApiResponse.success(response);
    }

    public record MessageIngestRequest(
            String tenantId,
            String channel,
            String customerId,
            String conversationId,
            String apiKey,
            Message message,
            List<PiiCustomPatternDto> customPatterns,
            Map<String, Object> options
    ) {}

    public record Message(String text) {}

    public record MessageIngestResponse(
            boolean accepted,
            String traceId,
            String conversationId,
            String status,
            Reply reply
    ) {}

    public record Reply(String type, String text) {}
}
