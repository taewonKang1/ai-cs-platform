package com.aics.backend.conversation.controller;

import com.aics.backend.conversation.entity.Conversation;
import com.aics.backend.conversation.entity.ConversationMessage;
import com.aics.backend.conversation.service.ConversationService;
import com.aics.backend.global.response.ApiResponse;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/conversations")
public class ConversationController {

    private final ConversationService conversationService;

    public ConversationController(ConversationService conversationService) {
        this.conversationService = conversationService;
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

    public record HandoffRequest(String agentId) {}
}
