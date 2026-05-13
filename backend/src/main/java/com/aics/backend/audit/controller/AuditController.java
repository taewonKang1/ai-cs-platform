package com.aics.backend.audit.controller;

import com.aics.backend.audit.entity.AuditLog;
import com.aics.backend.audit.service.AuditService;
import com.aics.backend.global.response.ApiResponse;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/audit")
public class AuditController {

    private final AuditService auditService;

    public AuditController(AuditService auditService) {
        this.auditService = auditService;
    }

    @GetMapping
    public ApiResponse<List<AuditLog>> getAuditLogs(@RequestParam UUID tenantId) {
        return ApiResponse.success(auditService.getAuditLogs(tenantId));
    }

    @GetMapping("/resource/{resourceId}")
    public ApiResponse<List<AuditLog>> getResourceAuditLogs(@PathVariable String resourceId) {
        return ApiResponse.success(auditService.getResourceAuditLogs(resourceId));
    }

    @PostMapping("/pii-access")
    public ApiResponse<AuditLog> logPiiAccess(@RequestBody PiiAccessAuditRequest request) {
        AuditLog log = auditService.log(
                request.tenantId(),
                "USER",
                request.userId(),
                "PII_ACCESS",
                "MESSAGE",
                request.messageId(),
                request.reason(),
                "{}"
        );
        return ApiResponse.success(log);
    }

    public record PiiAccessAuditRequest(
            UUID tenantId,
            String userId,
            String messageId,
            String reason
    ) {}
}
