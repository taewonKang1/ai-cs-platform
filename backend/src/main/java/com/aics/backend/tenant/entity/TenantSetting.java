package com.aics.backend.tenant.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;
import java.util.UUID;

@Entity
@Table(name = "tenant_setting")
public class TenantSetting {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(name = "default_locale")
    private String defaultLocale;

    @Column
    private String timezone;

    @Column(name = "raw_retention_days")
    private Integer rawRetentionDays;

    @Column(name = "handoff_enabled")
    private Boolean handoffEnabled;

    @Column(name = "auto_learning_enabled")
    private Boolean autoLearningEnabled;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;

    @Column(name = "updated_at", nullable = false)
    private LocalDateTime updatedAt;

    // Getters and setters
    public UUID getId() { return id; }
    public void setId(UUID id) { this.id = id; }

    public UUID getTenantId() { return tenantId; }
    public void setTenantId(UUID tenantId) { this.tenantId = tenantId; }

    public String getDefaultLocale() { return defaultLocale; }
    public void setDefaultLocale(String defaultLocale) { this.defaultLocale = defaultLocale; }

    public String getTimezone() { return timezone; }
    public void setTimezone(String timezone) { this.timezone = timezone; }

    public Integer getRawRetentionDays() { return rawRetentionDays; }
    public void setRawRetentionDays(Integer rawRetentionDays) { this.rawRetentionDays = rawRetentionDays; }

    public Boolean getHandoffEnabled() { return handoffEnabled; }
    public void setHandoffEnabled(Boolean handoffEnabled) { this.handoffEnabled = handoffEnabled; }

    public Boolean getAutoLearningEnabled() { return autoLearningEnabled; }
    public void setAutoLearningEnabled(Boolean autoLearningEnabled) { this.autoLearningEnabled = autoLearningEnabled; }

    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }

    public LocalDateTime getUpdatedAt() { return updatedAt; }
    public void setUpdatedAt(LocalDateTime updatedAt) { this.updatedAt = updatedAt; }
}
