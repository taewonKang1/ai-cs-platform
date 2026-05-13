package com.aics.backend.audit.repository;

import com.aics.backend.audit.entity.AuditLog;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface AuditLogRepository extends JpaRepository<AuditLog, UUID> {
    List<AuditLog> findByTenantId(UUID tenantId);
    List<AuditLog> findByResourceId(String resourceId);
}
