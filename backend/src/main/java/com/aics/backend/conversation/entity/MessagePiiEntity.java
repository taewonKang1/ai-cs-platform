package com.aics.backend.conversation.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "message_pii_entity")
public class MessagePiiEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private String id;

    @Column(name = "message_id", nullable = false)
    private String messageId;

    @Column(name = "entity_type", nullable = false)
    private String entityType;

    @Column(nullable = false)
    private String token;

    @Column(name = "vault_ref")
    private String vaultRef;

    @Column(name = "original_value_encrypted")
    private String originalValueEncrypted;

    @Column(precision = 5, scale = 4)
    private BigDecimal confidence;

    @Column
    private String detector;

    @Column(name = "start_index")
    private Integer startIndex;

    @Column(name = "end_index")
    private Integer endIndex;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;

    // Getters and setters
    public String getId() { return id; }
    public void setId(String id) { this.id = id; }

    public String getMessageId() { return messageId; }
    public void setMessageId(String messageId) { this.messageId = messageId; }

    public String getEntityType() { return entityType; }
    public void setEntityType(String entityType) { this.entityType = this.entityType; }

    public String getToken() { return token; }
    public void setToken(String token) { this.token = token; }

    public String getVaultRef() { return vaultRef; }
    public void setVaultRef(String vaultRef) { this.vaultRef = vaultRef; }

    public String getOriginalValueEncrypted() { return originalValueEncrypted; }
    public void setOriginalValueEncrypted(String originalValueEncrypted) { this.originalValueEncrypted = originalValueEncrypted; }

    public BigDecimal getConfidence() { return confidence; }
    public void setConfidence(BigDecimal confidence) { this.confidence = confidence; }

    public String getDetector() { return detector; }
    public void setDetector(String detector) { this.detector = detector; }

    public Integer getStartIndex() { return startIndex; }
    public void setStartIndex(Integer startIndex) { this.startIndex = startIndex; }

    public Integer getEndIndex() { return endIndex; }
    public void setEndIndex(Integer endIndex) { this.endIndex = endIndex; }

    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }
}