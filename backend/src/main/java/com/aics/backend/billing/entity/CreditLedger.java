package com.aics.backend.billing.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.UUID;

@Entity
@Table(name = "credit_ledger")
public class CreditLedger {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(name = "conversation_id")
    private UUID conversationId;

    @Column(name = "message_id")
    private UUID messageId;

    @Column(name = "event_type", nullable = false)
    private String eventType;

    @Column(name = "reserved_credit")
    private BigDecimal reservedCredit;

    @Column(name = "settled_credit")
    private BigDecimal settledCredit;

    @Column(nullable = false)
    @Enumerated(EnumType.STRING)
    private CreditLedgerStatus status;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;

    public enum CreditLedgerStatus {
        RESERVED, SETTLED, REFUNDED, FAILED
    }

    // Getters and setters
    public UUID getId() { return id; }
    public void setId(UUID id) { this.id = id; }

    public UUID getTenantId() { return tenantId; }
    public void setTenantId(UUID tenantId) { this.tenantId = tenantId; }

    public UUID getConversationId() { return conversationId; }
    public void setConversationId(UUID conversationId) { this.conversationId = conversationId; }

    public UUID getMessageId() { return messageId; }
    public void setMessageId(UUID messageId) { this.messageId = messageId; }

    public String getEventType() { return eventType; }
    public void setEventType(String eventType) { this.eventType = eventType; }

    public BigDecimal getReservedCredit() { return reservedCredit; }
    public void setReservedCredit(BigDecimal reservedCredit) { this.reservedCredit = reservedCredit; }

    public BigDecimal getSettledCredit() { return settledCredit; }
    public void setSettledCredit(BigDecimal settledCredit) { this.settledCredit = settledCredit; }

    public CreditLedgerStatus getStatus() { return status; }
    public void setStatus(CreditLedgerStatus status) { this.status = status; }

    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }
}
