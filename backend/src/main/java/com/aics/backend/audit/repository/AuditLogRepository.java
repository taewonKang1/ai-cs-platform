package com.aics.backend.audit.repository;

import com.aics.backend.audit.entity.AuditLog;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface AuditLogRepository extends JpaRepository<AuditLog, String> {
    List<AuditLog> findByTenantId(String tenantId);
    List<AuditLog> findByResourceId(String resourceId);
}