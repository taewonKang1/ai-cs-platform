package com.aics.backend.conversation.service;

import com.aics.backend.conversation.entity.Conversation;
import com.aics.backend.conversation.entity.ConversationMessage;
import com.aics.backend.conversation.repository.ConversationRepository;
import com.aics.backend.conversation.repository.ConversationMessageRepository;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

@Service
public class ConversationService {

    private final ConversationRepository conversationRepository;
    private final ConversationMessageRepository messageRepository;

    public ConversationService(ConversationRepository conversationRepository, ConversationMessageRepository messageRepository) {
        this.conversationRepository = conversationRepository;
        this.messageRepository = messageRepository;
    }

    public Conversation createConversation(String tenantId, String channel, String externalConversationId, String customerRef) {
        Conversation conversation = new Conversation();
        conversation.setTenantId(tenantId);
        conversation.setChannel(channel);
        conversation.setExternalConversationId(externalConversationId);
        conversation.setCustomerRef(customerRef);
        conversation.setStatus(Conversation.ConversationStatus.OPEN);
        conversation.setCreatedAt(LocalDateTime.now());
        conversation.setUpdatedAt(LocalDateTime.now());
        return conversationRepository.save(conversation);
    }

    public Optional<Conversation> getConversation(String conversationId) {
        return conversationRepository.findById(conversationId);
    }

    public List<Conversation> getConversations(String tenantId) {
        return conversationRepository.findByTenantId(tenantId);
    }

    public ConversationMessage saveMessage(String conversationId, ConversationMessage.SenderType senderType,
                                           String rawMessage, String maskedMessage, boolean hasPii, int piiCount, boolean aiGenerated) {
        ConversationMessage message = new ConversationMessage();
        message.setConversationId(conversationId);
        message.setSenderType(senderType);
        message.setRawMessageEncrypted(rawMessage); // In real implementation, encrypt
        message.setMaskedMessage(maskedMessage);
        message.setHasPii(hasPii);
        message.setPiiDetectedCount(piiCount);
        message.setAiGenerated(aiGenerated);
        message.setCreatedAt(LocalDateTime.now());
        return messageRepository.save(message);
    }

    public List<ConversationMessage> getMessages(String conversationId) {
        return messageRepository.findByConversationIdOrderByCreatedAt(conversationId);
    }

    public Conversation updateStatus(String conversationId, Conversation.ConversationStatus status) {
        Conversation conversation = conversationRepository.findById(conversationId).orElseThrow();
        conversation.setStatus(status);
        conversation.setUpdatedAt(LocalDateTime.now());
        return conversationRepository.save(conversation);
    }

    public Conversation handoff(String conversationId, String agentId) {
        Conversation conversation = conversationRepository.findById(conversationId).orElseThrow();
        conversation.setStatus(Conversation.ConversationStatus.HANDOFF);
        conversation.setAssignedAgentId(agentId);
        conversation.setUpdatedAt(LocalDateTime.now());
        return conversationRepository.save(conversation);
    }

    public Conversation close(String conversationId) {
        Conversation conversation = conversationRepository.findById(conversationId).orElseThrow();
        conversation.setStatus(Conversation.ConversationStatus.CLOSED);
        conversation.setUpdatedAt(LocalDateTime.now());
        return conversationRepository.save(conversation);
    }
}