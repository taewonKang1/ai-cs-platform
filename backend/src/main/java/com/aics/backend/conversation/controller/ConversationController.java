package com.aics.backend.conversation.controller;

import com.aics.backend.ai.dto.AiRagAskResponse;
import com.aics.backend.ai.service.AiService;
import com.aics.backend.conversation.entity.Conversation;
import com.aics.backend.conversation.entity.ConversationMessage;
import com.aics.backend.conversation.service.ConversationService;
import com.aics.backend.global.response.ApiResponse;
import com.aics.backend.pii.service.PiiService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/conversations")
public class ConversationController {

    private final ConversationService conversationService;
    private final AiService aiService;
    private final PiiService piiService;
    private final Long aiFastApiCompanyId;

    public ConversationController(ConversationService conversationService,
                                  AiService aiService,
                                  PiiService piiService,
                                  @Value("${aics.ai.fastapi-company-id:1}") Long aiFastApiCompanyId) {
        this.conversationService = conversationService;
        this.aiService = aiService;
        this.piiService = piiService;
        this.aiFastApiCompanyId = aiFastApiCompanyId;
    }

    @GetMapping
    public ApiResponse<List<Conversation>> getConversations(@RequestParam UUID tenantId) {
        List<Conversation> conversations = conversationService.getConversations(tenantId);
        return ApiResponse.success(conversations);
    }

    @GetMapping("/{conversationId}")
    public ApiResponse<Conversation> getConversation(@PathVariable UUID conversationId) {
        return conversationService.getConversation(conversationId)
                .map(ApiResponse::success)
                .orElse(ApiResponse.error("Conversation not found"));
    }

    @GetMapping("/{conversationId}/messages")
    public ApiResponse<List<ConversationMessage>> getMessages(@PathVariable UUID conversationId) {
        List<ConversationMessage> messages = conversationService.getMessages(conversationId);
        return ApiResponse.success(messages);
    }

    @PostMapping("/{conversationId}/handoff")
    public ApiResponse<Conversation> handoff(@PathVariable UUID conversationId, @RequestBody HandoffRequest request) {
        Conversation conversation = conversationService.handoff(conversationId, request.agentId());
        return ApiResponse.success(conversation);
    }

    @PostMapping("/{conversationId}/close")
    public ApiResponse<Conversation> close(@PathVariable UUID conversationId) {
        Conversation conversation = conversationService.close(conversationId);
        return ApiResponse.success(conversation);
    }

    @PostMapping("/{conversationId}/messages/agent")
    public ApiResponse<ConversationMessage> sendAgentMessage(@PathVariable UUID conversationId, @RequestBody AgentMessageRequest request) {
        ConversationMessage message = conversationService.saveAgentMessage(conversationId, request.message(), request.agentId());
        return ApiResponse.success(message);
    }

    @PostMapping("/{conversationId}/agent-assist/ask")
    public ApiResponse<AiRagAskResponse> askAgentAssist(@PathVariable UUID conversationId, @RequestBody AgentAssistRequest request) {
        Optional<Conversation> conversation = conversationService.getConversation(conversationId);
        if (conversation.isEmpty()) {
            return ApiResponse.error("Conversation not found");
        }
        List<ConversationMessage> messages = conversationService.getMessages(conversationId);
        String prompt = buildMaskedAgentAssistQuestion(request.question(), messages);
        String maskedPrompt = piiService.maskText("agent-assist-" + conversationId, conversation.get().getTenantId(), prompt).maskedText();
        AiRagAskResponse response = aiService.ask(aiFastApiCompanyId, null, maskedPrompt);
        return ApiResponse.success(response);
    }

    private String buildMaskedAgentAssistQuestion(String question, List<ConversationMessage> messages) {
        StringBuilder prompt = new StringBuilder();
        prompt.append("""
                상담원 전용 내부 질의입니다.
                아래 상담 기록은 개인정보 보호를 위해 masked_message만 포함합니다.
                원본 개인정보를 추정하거나 복원하지 말고, 마스킹된 기록과 지식베이스 근거만 사용해 상담원을 도와주세요.

                [현재 상담 기록 - masked only]
                """);

        int start = Math.max(0, messages.size() - 30);
        for (int index = start; index < messages.size(); index += 1) {
            ConversationMessage message = messages.get(index);
            prompt
                    .append("- ")
                    .append(message.getCreatedAt())
                    .append(" ")
                    .append(message.getSenderType())
                    .append(": ")
                    .append(sanitizeMaskedMessage(message.getMaskedMessage()))
                    .append("\n");
        }

        prompt
                .append("\n[상담원 질문]\n")
                .append(question == null ? "" : question.trim());
        return prompt.toString();
    }

    private String sanitizeMaskedMessage(String message) {
        if (message == null || message.isBlank()) {
            return "(empty)";
        }
        return message.replaceAll("[\\r\\n]+", " ").trim();
    }

    public record HandoffRequest(String agentId) {}
    public record AgentMessageRequest(String agentId, String message) {}
    public record AgentAssistRequest(String question) {}
}
