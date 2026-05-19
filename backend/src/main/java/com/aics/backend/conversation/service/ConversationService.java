package com.aics.backend.conversation.service;

import com.aics.backend.conversation.entity.Conversation;
import com.aics.backend.conversation.entity.ConversationMessage;
import com.aics.backend.conversation.repository.ConversationRepository;
import com.aics.backend.conversation.repository.ConversationMessageRepository;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
public class ConversationService {

    private final ConversationRepository conversationRepository;
    private final ConversationMessageRepository messageRepository;

    public ConversationService(ConversationRepository conversationRepository, ConversationMessageRepository messageRepository) {
        this.conversationRepository = conversationRepository;
        this.messageRepository = messageRepository;
    }

    public Conversation createConversation(UUID tenantId, String channel, String externalConversationId, String customerRef) {
        return createConversationWithResult(tenantId, channel, externalConversationId, customerRef).conversation();
    }

    public ConversationCreation createConversationWithResult(UUID tenantId, String channel, String externalConversationId, String customerRef) {
        if (externalConversationId != null && !externalConversationId.isBlank()) {
            Optional<Conversation> existing = conversationRepository
                    .findFirstByTenantIdAndChannelAndExternalConversationIdOrderByUpdatedAtDesc(tenantId, channel, externalConversationId);
            if (existing.isPresent()) {
                Conversation conversation = existing.get();
                boolean newlyOpened = false;
                if ((conversation.getCustomerRef() == null || conversation.getCustomerRef().isBlank()) && customerRef != null) {
                    conversation.setCustomerRef(customerRef);
                }
                if (conversation.getStatus() == Conversation.ConversationStatus.CLOSED) {
                    conversation.setStatus(Conversation.ConversationStatus.OPEN);
                    conversation.setAssignedAgentId(null);
                    newlyOpened = true;
                }
                conversation.setUpdatedAt(LocalDateTime.now());
                return new ConversationCreation(conversationRepository.save(conversation), newlyOpened);
            }
        }

        Conversation conversation = new Conversation();
        conversation.setTenantId(tenantId);
        conversation.setChannel(channel);
        conversation.setExternalConversationId(externalConversationId);
        conversation.setCustomerRef(customerRef);
        conversation.setStatus(Conversation.ConversationStatus.OPEN);
        conversation.setCreatedAt(LocalDateTime.now());
        conversation.setUpdatedAt(LocalDateTime.now());
        return new ConversationCreation(conversationRepository.save(conversation), true);
    }

    public record ConversationCreation(Conversation conversation, boolean newlyOpened) {}

    public Optional<Conversation> getConversation(UUID conversationId) {
        return conversationRepository.findById(conversationId);
    }

    public List<Conversation> getConversations(UUID tenantId) {
        return conversationRepository.findByTenantIdOrderByUpdatedAtDesc(tenantId);
    }

    public ConversationMessage saveMessage(UUID conversationId, ConversationMessage.SenderType senderType,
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
        ConversationMessage saved = messageRepository.save(message);
        conversationRepository.findById(conversationId).ifPresent(conversation -> {
            conversation.setUpdatedAt(LocalDateTime.now());
            conversationRepository.save(conversation);
        });
        return saved;
    }

    public ConversationMessage saveAgentMessage(UUID conversationId, String message, String agentId) {
        Conversation conversation = conversationRepository.findById(conversationId).orElseThrow();
        conversation.setStatus(Conversation.ConversationStatus.HANDOFF);
        conversation.setAssignedAgentId(agentId);
        conversation.setUpdatedAt(LocalDateTime.now());
        conversationRepository.save(conversation);

        return saveMessage(
                conversationId,
                ConversationMessage.SenderType.HUMAN_AGENT,
                message,
                message,
                false,
                0,
                false
        );
    }

    public List<ConversationMessage> getMessages(UUID conversationId) {
        return messageRepository.findByConversationIdOrderByCreatedAt(conversationId);
    }

    public Conversation updateStatus(UUID conversationId, Conversation.ConversationStatus status) {
        Conversation conversation = conversationRepository.findById(conversationId).orElseThrow();
        conversation.setStatus(status);
        conversation.setUpdatedAt(LocalDateTime.now());
        return conversationRepository.save(conversation);
    }

    public Conversation handoff(UUID conversationId, String agentId) {
        Conversation conversation = conversationRepository.findById(conversationId).orElseThrow();
        if (conversation.getStatus() == Conversation.ConversationStatus.HANDOFF) {
            return conversation;
        }
        conversation.setStatus(Conversation.ConversationStatus.HANDOFF);
        conversation.setAssignedAgentId(agentId);
        conversation.setUpdatedAt(LocalDateTime.now());
        return conversationRepository.save(conversation);
    }

    public Conversation close(UUID conversationId) {
        Conversation conversation = conversationRepository.findById(conversationId).orElseThrow();
        conversation.setStatus(Conversation.ConversationStatus.CLOSED);
        conversation.setUpdatedAt(LocalDateTime.now());
        return conversationRepository.save(conversation);
    }
}
