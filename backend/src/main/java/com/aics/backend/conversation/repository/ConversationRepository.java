package com.aics.backend.conversation.repository;

import com.aics.backend.conversation.entity.Conversation;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface ConversationRepository extends JpaRepository<Conversation, UUID> {
    List<Conversation> findByTenantId(UUID tenantId);
    List<Conversation> findByTenantIdOrderByUpdatedAtDesc(UUID tenantId);
    Optional<Conversation> findFirstByTenantIdAndChannelAndExternalConversationIdOrderByUpdatedAtDesc(
            UUID tenantId,
            String channel,
            String externalConversationId
    );
}
