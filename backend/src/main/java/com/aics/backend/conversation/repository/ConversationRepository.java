package com.aics.backend.conversation.repository;

import com.aics.backend.conversation.entity.Conversation;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface ConversationRepository extends JpaRepository<Conversation, String> {
    List<Conversation> findByTenantId(String tenantId);
}