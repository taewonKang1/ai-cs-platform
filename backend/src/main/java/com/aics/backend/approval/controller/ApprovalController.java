package com.aics.backend.approval.controller;

import com.aics.backend.approval.entity.ApprovalRequest;
import com.aics.backend.approval.service.ApprovalService;
import com.aics.backend.global.response.ApiResponse;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/approvals")
public class ApprovalController {

    private final ApprovalService approvalService;

    public ApprovalController(ApprovalService approvalService) {
        this.approvalService = approvalService;
    }

    @GetMapping
    public ApiResponse<List<ApprovalRequest>> getPendingApprovals(@RequestParam UUID tenantId) {
        return ApiResponse.success(approvalService.getPendingRequests(tenantId));
    }

    @GetMapping("/{approvalId}")
    public ApiResponse<ApprovalRequest> getApproval(@PathVariable UUID approvalId) {
        return approvalService.getApprovalRequest(approvalId)
                .map(ApiResponse::success)
                .orElse(ApiResponse.error("Approval request not found"));
    }

    @PostMapping
    public ApiResponse<ApprovalRequest> createApproval(@RequestBody CreateApprovalRequest request) {
        ApprovalRequest approval = approvalService.createApprovalRequest(
                request.tenantId(),
                request.requestType(),
                request.proposedAction(),
                request.reason(),
                request.riskLevel(),
                request.requestedByAgent()
        );
        return ApiResponse.success(approval);
    }

    @PostMapping("/{approvalId}/approve")
    public ApiResponse<ApprovalRequest> approve(@PathVariable UUID approvalId, @RequestBody ApprovalDecisionRequest request) {
        return ApiResponse.success(approvalService.approve(approvalId, request.approverId()));
    }

    @PostMapping("/{approvalId}/reject")
    public ApiResponse<ApprovalRequest> reject(@PathVariable UUID approvalId, @RequestBody ApprovalDecisionRequest request) {
        return ApiResponse.success(approvalService.reject(approvalId, request.approverId()));
    }

    public record CreateApprovalRequest(
            UUID tenantId,
            String requestType,
            String proposedAction,
            String reason,
            String riskLevel,
            String requestedByAgent
    ) {}

    public record ApprovalDecisionRequest(String approverId) {}
}
