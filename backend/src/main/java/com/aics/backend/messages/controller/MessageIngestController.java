package com.aics.backend.messages.controller;

import com.aics.backend.agent.service.AgentExecutionService;
import com.aics.backend.apikey.service.ApiKeyService;
import com.aics.backend.billing.service.BillingService;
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
import com.aics.backend.tenant.entity.Tenant;
import com.aics.backend.tenant.service.TenantService;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/messages")
public class MessageIngestController {

    private static final String CREDIT_EXHAUSTED_HANDOFF_REPLY = "크레딧이 모두 소진되어 상담원에게 연결했습니다.";

    private static final String PII_SAFE_HANDOFF_REPLY = "개인정보 보호 확인이 필요해 상담원에게 연결했습니다.";

    private static final String HUMAN_AGENT_PENDING_REPLY = "상담원이 요청을 확인 중입니다.";
    private static final String PII_UNAVAILABLE_CUSTOMER_PLACEHOLDER = "개인정보 마스킹을 일시적으로 사용할 수 없어 원문 메시지는 숨기고 상담원에게 연결했습니다.";

    private final ApiKeyService apiKeyService;
    private final RateLimitService rateLimitService;
    private final PiiService piiService;
    private final ConversationService conversationService;
    private final AgentExecutionService agentExecutionService;
    private final BillingService billingService;
    private final TenantService tenantService;

    public MessageIngestController(ApiKeyService apiKeyService, RateLimitService rateLimitService, PiiService piiService,
                                   ConversationService conversationService, AgentExecutionService agentExecutionService,
                                   BillingService billingService,
                                   TenantService tenantService) {
        this.apiKeyService = apiKeyService;
        this.rateLimitService = rateLimitService;
        this.piiService = piiService;
        this.conversationService = conversationService;
        this.agentExecutionService = agentExecutionService;
        this.billingService = billingService;
        this.tenantService = tenantService;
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

        var tenantOpt = tenantService.getTenant(tenantId);
        if (tenantOpt.isEmpty()) {
            return ApiResponse.error("Invalid tenant_id");
        }

        Tenant tenant = tenantOpt.get();
        if (tenant.getStatus() == Tenant.TenantStatus.SUSPENDED) {
            return ApiResponse.error("Tenant is suspended");
        }
        if (tenant.getStatus() == Tenant.TenantStatus.DELETED) {
            return ApiResponse.error("Tenant is deleted");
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
        var conversationCreation = conversationService.createConversationWithResult(
                tenantId, request.channel(), request.conversationId(), request.customerId()
        );
        Conversation conversation = conversationCreation.conversation();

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
            ConversationMessage message = conversationService.saveMessage(
                    conversation.getId(),
                    ConversationMessage.SenderType.CUSTOMER,
                    null,
                    PII_UNAVAILABLE_CUSTOMER_PLACEHOLDER,
                    true,
                    0,
                    false
            );
            handoffIfNeeded(conversation);
            saveSystemNotice(conversation.getId(), PII_SAFE_HANDOFF_REPLY);
            billingService.chargeMessageUsage(
                    tenantId,
                    conversation.getId(),
                    message.getId(),
                    "MESSAGE_INGEST_SAFE_HANDOFF",
                    request.message().text(),
                    PII_SAFE_HANDOFF_REPLY,
                    0,
                    false
            );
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
            handoffIfNeeded(conversation);
            saveSystemNotice(conversation.getId(), PII_SAFE_HANDOFF_REPLY);
            billingService.chargeMessageUsage(
                    tenantId,
                    conversation.getId(),
                    message.getId(),
                    "MESSAGE_INGEST_SAFE_HANDOFF",
                    request.message().text(),
                    PII_SAFE_HANDOFF_REPLY,
                    piiResponse.entities().size(),
                    false
            );
            return ApiResponse.success(new MessageIngestResponse(
                    true,
                    traceId,
                    conversation.getId().toString(),
                    "HANDOFF",
                    new Reply("SAFE_HANDOFF", PII_SAFE_HANDOFF_REPLY)
            ));
        }

        if (conversationCreation.newlyOpened() && billingService.isCreditExhausted(tenantId)) {
            handoffIfNeeded(conversation);
            saveSystemNotice(conversation.getId(), CREDIT_EXHAUSTED_HANDOFF_REPLY);
            return ApiResponse.success(new MessageIngestResponse(
                    true,
                    traceId,
                    conversation.getId().toString(),
                    "HANDOFF",
                    new Reply("CREDIT_EXHAUSTED_HANDOFF", CREDIT_EXHAUSTED_HANDOFF_REPLY)
            ));
        }

        if (conversation.getStatus() == Conversation.ConversationStatus.HANDOFF) {
            saveSystemNotice(conversation.getId(), HUMAN_AGENT_PENDING_REPLY);
            billingService.chargeMessageUsage(
                    tenantId,
                    conversation.getId(),
                    message.getId(),
                    "MESSAGE_INGEST_HUMAN_PENDING",
                    request.message().text(),
                    HUMAN_AGENT_PENDING_REPLY,
                    piiResponse.entities().size(),
                    false
            );
            return ApiResponse.success(new MessageIngestResponse(
                    true,
                    traceId,
                    conversation.getId().toString(),
                    "HANDOFF",
                    new Reply("HUMAN_AGENT_PENDING", HUMAN_AGENT_PENDING_REPLY)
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
            handoffIfNeeded(conversation);
        }

        PiiMaskingResponse aiReplyPiiResponse;
        try {
            aiReplyPiiResponse = piiService.maskText(
                    traceId + "_ai_reply",
                    tenantId,
                    agentResponse.reply(),
                    request.customPatterns(),
                    request.options()
            );
        } catch (RuntimeException e) {
            handoffIfNeeded(conversation);
            saveSystemNotice(conversation.getId(), PII_SAFE_HANDOFF_REPLY);
            billingService.chargeMessageUsage(
                    tenantId,
                    conversation.getId(),
                    message.getId(),
                    "MESSAGE_INGEST_AI_REPLY_MASKING_FAILED",
                    request.message().text(),
                    PII_SAFE_HANDOFF_REPLY,
                    piiResponse.entities().size(),
                    false
            );
            return ApiResponse.success(new MessageIngestResponse(
                    true,
                    traceId,
                    conversation.getId().toString(),
                    "HANDOFF",
                    new Reply("SAFE_HANDOFF", PII_SAFE_HANDOFF_REPLY)
            ));
        }

        if (aiReplyPiiResponse.failedClosed() || aiReplyPiiResponse.maskedText() == null || aiReplyPiiResponse.maskedText().isBlank()) {
            handoffIfNeeded(conversation);
            saveSystemNotice(conversation.getId(), PII_SAFE_HANDOFF_REPLY);
            billingService.chargeMessageUsage(
                    tenantId,
                    conversation.getId(),
                    message.getId(),
                    "MESSAGE_INGEST_AI_REPLY_SAFE_HANDOFF",
                    request.message().text(),
                    PII_SAFE_HANDOFF_REPLY,
                    piiResponse.entities().size() + aiReplyPiiResponse.entities().size(),
                    false
            );
            return ApiResponse.success(new MessageIngestResponse(
                    true,
                    traceId,
                    conversation.getId().toString(),
                    "HANDOFF",
                    new Reply("SAFE_HANDOFF", PII_SAFE_HANDOFF_REPLY)
            ));
        }

        String safeAgentReply = aiReplyPiiResponse.maskedText();

        // Save AI response
        ConversationMessage aiMessage = conversationService.saveMessage(
                conversation.getId(),
                ConversationMessage.SenderType.AI,
                safeAgentReply,
                safeAgentReply,
                aiReplyPiiResponse.hasPii(),
                aiReplyPiiResponse.entities().size(),
                true
        );
        billingService.chargeMessageUsage(
                tenantId,
                conversation.getId(),
                aiMessage.getId(),
                agentResponse.handoffRequired() ? "MESSAGE_INGEST_AI_HANDOFF" : "MESSAGE_INGEST_AI",
                request.message().text(),
                safeAgentReply,
                piiResponse.entities().size() + aiReplyPiiResponse.entities().size(),
                true
        );

        MessageIngestResponse response = new MessageIngestResponse(
                true,
                traceId,
                conversation.getId().toString(),
                agentResponse.handoffRequired() ? "HANDOFF" : "PROCESSING",
                new Reply(agentResponse.handoffRequired() ? "SAFE_HANDOFF" : "AI_MESSAGE", safeAgentReply)
        );

        return ApiResponse.success(response);
    }

    private void handoffIfNeeded(Conversation conversation) {
        if (conversation.getStatus() != Conversation.ConversationStatus.HANDOFF) {
            conversationService.handoff(conversation.getId(), "system");
            conversation.setStatus(Conversation.ConversationStatus.HANDOFF);
        }
    }

    private ConversationMessage saveSystemNotice(UUID conversationId, String text) {
        return conversationService.saveMessage(
                conversationId,
                ConversationMessage.SenderType.ADMIN,
                text,
                text,
                false,
                0,
                false
        );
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
