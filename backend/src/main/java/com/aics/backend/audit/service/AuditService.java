package com.aics.backend.audit.service;

import com.aics.backend.audit.entity.AuditLog;
import com.aics.backend.audit.repository.AuditLogRepository;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;

@Service
public class AuditService {

    private final AuditLogRepository auditLogRepository;

    public AuditService(AuditLogRepository auditLogRepository) {
        this.auditLogRepository = auditLogRepository;
    }

    public AuditLog log(String tenantId, String actorType, String actorId, String action,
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

    public List<AuditLog> getAuditLogs(String tenantId) {
        return auditLogRepository.findByTenantId(tenantId);
    }

    public List<AuditLog> getResourceAuditLogs(String resourceId) {
        return auditLogRepository.findByResourceId(resourceId);
    }

    // 특정 작업에 대한 감시 메서드들
    public void logPiiAccess(String tenantId, String userId, String messageId, String reason) {
        log(tenantId, "USER", userId, "PII_ACCESS", "MESSAGE", messageId, reason, "{}");
    }

    public void logAiGeneration(String tenantId, String conversationId, String messageId, String intent) {
        log(tenantId, "AI", "AGENT_RUNTIME", "AI_RESPONSE_GENERATED", "MESSAGE", messageId, intent, "{}");
    }

    public void logToolExecution(String tenantId, String toolName, String status) {
        log(tenantId, "SYSTEM", "TOOL_GATEWAY", "TOOL_EXECUTED", "TOOL", toolName, status, "{}");
    }

    public void logApprovalDecision(String tenantId, String approverId, String requestId, String decision) {
        log(tenantId, "USER", approverId, "APPROVAL_" + decision.toUpperCase(), "APPROVAL", requestId, "", "{}");
    }

    public void logApiKeySuspension(String tenantId, String apiKeyId, String reason) {
        log(tenantId, "SYSTEM", "ADMIN", "API_KEY_SUSPENDED", "API_KEY", apiKeyId, reason, "{}");
    }

    public void logCreditSettlement(String tenantId, String ledgerId, String amount) {
        log(tenantId, "SYSTEM", "BILLING_ENGINE", "CREDIT_SETTLED", "LEDGER", ledgerId, "", amount);
    }
}