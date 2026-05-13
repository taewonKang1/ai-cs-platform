package com.aics.backend.conversation.repository;

import com.aics.backend.conversation.entity.MessagePiiEntity;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface MessagePiiEntityRepository extends JpaRepository<MessagePiiEntity, UUID> {
    List<MessagePiiEntity> findByMessageId(UUID messageId);
}
