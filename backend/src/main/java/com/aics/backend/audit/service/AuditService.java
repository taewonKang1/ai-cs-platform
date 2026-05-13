package com.aics.backend.audit.service;

import com.aics.backend.audit.entity.AuditLog;
import com.aics.backend.audit.repository.AuditLogRepository;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

@Service
public class AuditService {

    private final AuditLogRepository auditLogRepository;

    public AuditService(AuditLogRepository auditLogRepository) {
        this.auditLogRepository = auditLogRepository;
    }

    public AuditLog log(UUID tenantId, String actorType, String actorId, String action,
                        String resourceType, String resourceId, String reason, String metadata) {
        AuditLog log = new AuditLog();
        log.setTenantId(tenantId);
        log.setActorType(actorType);
        log.setActorId(actorId);
        log.setAction(action);
        log.setResourceType(resourceType);
        log.setResourceId(resourceId);
        log.setReason(reason);
        log.setMetadata(metadata);
        log.setCreatedAt(LocalDateTime.now());
        return auditLogRepository.save(log);
    }

    public List<AuditLog> getAuditLogs(UUID tenantId) {
        return auditLogRepository.findByTenantId(tenantId);
    }

    public List<AuditLog> getResourceAuditLogs(String resourceId) {
        return auditLogRepository.findByResourceId(resourceId);
    }

    // 특정 작업에 대한 감시 메서드들
    public void logPiiAccess(UUID tenantId, String userId, UUID messageId, String reason) {
        log(tenantId, "USER", userId, "PII_ACCESS", "MESSAGE", messageId.toString(), reason, "{}");
    }

    public void logAiGeneration(UUID tenantId, UUID conversationId, UUID messageId, String intent) {
        log(tenantId, "AI", "AGENT_RUNTIME", "AI_RESPONSE_GENERATED", "MESSAGE", messageId.toString(), intent, "{}");
    }

    public void logToolExecution(UUID tenantId, String toolName, String status) {
        log(tenantId, "SYSTEM", "TOOL_GATEWAY", "TOOL_EXECUTED", "TOOL", toolName, status, "{}");
    }

    public void logApprovalDecision(UUID tenantId, String approverId, UUID requestId, String decision) {
        log(tenantId, "USER", approverId, "APPROVAL_" + decision.toUpperCase(), "APPROVAL", requestId.toString(), "", "{}");
    }

    public void logApiKeySuspension(UUID tenantId, UUID apiKeyId, String reason) {
        log(tenantId, "SYSTEM", "ADMIN", "API_KEY_SUSPENDED", "API_KEY", apiKeyId.toString(), reason, "{}");
    }

    public void logCreditSettlement(UUID tenantId, UUID ledgerId, String amount) {
        log(tenantId, "SYSTEM", "BILLING_ENGINE", "CREDIT_SETTLED", "LEDGER", ledgerId.toString(), "", amount);
    }
}
