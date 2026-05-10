package com.aics.backend.messages.controller;

import com.aics.backend.agent.service.AgentExecutionService;
import com.aics.backend.apikey.service.ApiKeyService;
import com.aics.backend.conversation.entity.Conversation;
import com.aics.backend.conversation.entity.ConversationMessage;
import com.aics.backend.conversation.service.ConversationService;
import com.aics.backend.global.response.ApiResponse;
import com.aics.backend.pii.service.PiiService;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/v1/messages")
public class MessageIngestController {

    private final ApiKeyService apiKeyService;
    private final PiiService piiService;
    private final ConversationService conversationService;
    private final AgentExecutionService agentExecutionService;

    public MessageIngestController(ApiKeyService apiKeyService, PiiService piiService,
                                   ConversationService conversationService, AgentExecutionService agentExecutionService) {
        this.apiKeyService = apiKeyService;
        this.piiService = piiService;
        this.conversationService = conversationService;
        this.agentExecutionService = agentExecutionService;
    }

    @PostMapping("/ingest")
    public ApiResponse<MessageIngestResponse> ingest(@RequestBody MessageIngestRequest request) {
        // Validate API Key
        var apiKeyOpt = apiKeyService.validateApiKey(request.apiKey());
        if (apiKeyOpt.isEmpty()) {
            return ApiResponse.error("Invalid API Key");
        }
        String tenantId = apiKeyOpt.get().getTenantId();

        // Create or get conversation
        Conversation conversation = conversationService.createConversation(
                tenantId, request.channel(), request.conversationId(), request.customerId()
        );

        // PII Masking
        var piiResponse = piiService.maskText("trace_" + System.currentTimeMillis(), tenantId, request.message().text());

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

        // Execute Agent
        var agentResponse = agentExecutionService.execute(
                "trace_" + System.currentTimeMillis(),
                tenantId,
                conversation.getId(),
                piiResponse.maskedText()
        );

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
                "trace_" + System.currentTimeMillis(),
                conversation.getId(),
                "PROCESSING",
                new Reply("AI_MESSAGE", agentResponse.reply())
        );

        return ApiResponse.success(response);
    }

    public record MessageIngestRequest(
            String tenantId,
            String channel,
            String customerId,
            String conversationId,
            String apiKey,
            Message message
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