package com.aics.backend.conversation.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;
import java.util.UUID;

@Entity
@Table(name = "conversation_message")
public class ConversationMessage {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "conversation_id", nullable = false)
    private UUID conversationId;

    @Column(name = "sender_type", nullable = false)
    @Enumerated(EnumType.STRING)
    private SenderType senderType;

    @Column(name = "raw_message_vault_ref")
    private String rawMessageVaultRef;

    @Column(name = "raw_message_encrypted")
    private String rawMessageEncrypted;

    @Column(name = "masked_message", nullable = false)
    private String maskedMessage;

    @Column(name = "has_pii", nullable = false)
    private Boolean hasPii;

    @Column(name = "pii_detected_count", nullable = false)
    private Integer piiDetectedCount;

    @Column(name = "ai_generated", nullable = false)
    private Boolean aiGenerated;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;

    public enum SenderType {
        CUSTOMER, AI, HUMAN_AGENT, ADMIN
    }

    // Getters and setters
    public UUID getId() { return id; }
    public void setId(UUID id) { this.id = id; }

    public UUID getConversationId() { return conversationId; }
    public void setConversationId(UUID conversationId) { this.conversationId = conversationId; }

    public SenderType getSenderType() { return senderType; }
    public void setSenderType(SenderType senderType) { this.senderType = senderType; }

    public String getRawMessageVaultRef() { return rawMessageVaultRef; }
    public void setRawMessageVaultRef(String rawMessageVaultRef) { this.rawMessageVaultRef = rawMessageVaultRef; }

    public String getRawMessageEncrypted() { return rawMessageEncrypted; }
    public void setRawMessageEncrypted(String rawMessageEncrypted) { this.rawMessageEncrypted = rawMessageEncrypted; }

    public String getMaskedMessage() { return maskedMessage; }
    public void setMaskedMessage(String maskedMessage) { this.maskedMessage = maskedMessage; }

    public Boolean getHasPii() { return hasPii; }
    public void setHasPii(Boolean hasPii) { this.hasPii = hasPii; }

    public Integer getPiiDetectedCount() { return piiDetectedCount; }
    public void setPiiDetectedCount(Integer piiDetectedCount) { this.piiDetectedCount = piiDetectedCount; }

    public Boolean getAiGenerated() { return aiGenerated; }
    public void setAiGenerated(Boolean aiGenerated) { this.aiGenerated = aiGenerated; }

    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }
}
