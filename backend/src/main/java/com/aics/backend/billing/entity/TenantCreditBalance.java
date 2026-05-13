package com.aics.backend.billing.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.UUID;

@Entity
@Table(name = "tenant_credit_balance")
public class TenantCreditBalance {

    @Id
    private UUID tenantId;

    @Column(name = "plan_id")
    private String planId;

    @Column(name = "included_credits", nullable = false)
    private BigDecimal includedCredits;

    @Column(name = "purchased_credits", nullable = false)
    private BigDecimal purchasedCredits;

    @Column(name = "used_credits", nullable = false)
    private BigDecimal usedCredits;

    @Column(name = "remaining_credits", nullable = false)
    private BigDecimal remainingCredits;

    @Column(name = "billing_period_start", nullable = false)
    private LocalDate billingPeriodStart;

    @Column(name = "billing_period_end", nullable = false)
    private LocalDate billingPeriodEnd;

    @Column(nullable = false)
    @Enumerated(EnumType.STRING)
    private CreditStatus status;

    @Column(name = "updated_at", nullable = false)
    private LocalDateTime updatedAt;

    public enum CreditStatus {
        ACTIVE, WARNING, EXHAUSTED
    }

    // Getters and setters
    public UUID getTenantId() { return tenantId; }
    public void setTenantId(UUID tenantId) { this.tenantId = tenantId; }

    public String getPlanId() { return planId; }
    public void setPlanId(String planId) { this.planId = planId; }

    public BigDecimal getIncludedCredits() { return includedCredits; }
    public void setIncludedCredits(BigDecimal includedCredits) { this.includedCredits = includedCredits; }

    public BigDecimal getPurchasedCredits() { return purchasedCredits; }
    public void setPurchasedCredits(BigDecimal purchasedCredits) { this.purchasedCredits = purchasedCredits; }

    public BigDecimal getUsedCredits() { return usedCredits; }
    public void setUsedCredits(BigDecimal usedCredits) { this.usedCredits = usedCredits; }

    public BigDecimal getRemainingCredits() { return remainingCredits; }
    public void setRemainingCredits(BigDecimal remainingCredits) { this.remainingCredits = remainingCredits; }

    public LocalDate getBillingPeriodStart() { return billingPeriodStart; }
    public void setBillingPeriodStart(LocalDate billingPeriodStart) { this.billingPeriodStart = billingPeriodStart; }

    public LocalDate getBillingPeriodEnd() { return billingPeriodEnd; }
    public void setBillingPeriodEnd(LocalDate billingPeriodEnd) { this.billingPeriodEnd = billingPeriodEnd; }

    public CreditStatus getStatus() { return status; }
    public void setStatus(CreditStatus status) { this.status = status; }

    public LocalDateTime getUpdatedAt() { return updatedAt; }
    public void setUpdatedAt(LocalDateTime updatedAt) { this.updatedAt = updatedAt; }
}
