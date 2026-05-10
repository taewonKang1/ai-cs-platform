package com.aics.backend.conversation.repository;

import com.aics.backend.conversation.entity.MessagePiiEntity;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface MessagePiiEntityRepository extends JpaRepository<MessagePiiEntity, String> {
    List<MessagePiiEntity> findByMessageId(String messageId);
}