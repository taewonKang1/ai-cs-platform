package com.aics.backend.billing.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "credit_ledger")
public class CreditLedger {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private String id;

    @Column(name = "tenant_id", nullable = false)
    private String tenantId;

    @Column(name = "conversation_id")
    private String conversationId;

    @Column(name = "message_id")
    private String messageId;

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
    public String getId() { return id; }
    public void setId(String id) { this.id = id; }

    public String getTenantId() { return tenantId; }
    public void setTenantId(String tenantId) { this.tenantId = tenantId; }

    public String getConversationId() { return conversationId; }
    public void setConversationId(String conversationId) { this.conversationId = conversationId; }

    public String getMessageId() { return messageId; }
    public void setMessageId(String messageId) { this.messageId = messageId; }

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