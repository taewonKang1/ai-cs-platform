package com.aics.backend.approval.service;

import com.aics.backend.approval.entity.ApprovalRequest;
import com.aics.backend.approval.repository.ApprovalRequestRepository;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
public class ApprovalService {

    private final ApprovalRequestRepository approvalRepository;

    public ApprovalService(ApprovalRequestRepository approvalRepository) {
        this.approvalRepository = approvalRepository;
    }

    public ApprovalRequest createApprovalRequest(UUID tenantId, String requestType, String proposedAction,
                                                  String reason, String riskLevel, String requestedByAgent) {
        ApprovalRequest request = new ApprovalRequest();
        request.setTenantId(tenantId);
        request.setRequestType(requestType);
        request.setProposedAction(proposedAction);
        request.setReason(reason);
        request.setRiskLevel(riskLevel);
        request.setRequestedByAgent(requestedByAgent);
        request.setStatus(ApprovalRequest.ApprovalStatus.PENDING);
        request.setCreatedAt(LocalDateTime.now());
        return approvalRepository.save(request);
    }

    public Optional<ApprovalRequest> getApprovalRequest(UUID requestId) {
        return approvalRepository.findById(requestId);
    }

    public List<ApprovalRequest> getPendingRequests(UUID tenantId) {
        List<ApprovalRequest> all = approvalRepository.findByTenantId(tenantId);
        return all.stream()
                .filter(r -> r.getStatus() == ApprovalRequest.ApprovalStatus.PENDING)
                .toList();
    }

    public ApprovalRequest approve(UUID requestId, String approverId) {
        ApprovalRequest request = approvalRepository.findById(requestId).orElseThrow();
        request.setStatus(ApprovalRequest.ApprovalStatus.APPROVED);
        request.setApprovedBy(approverId);
        request.setResolvedAt(LocalDateTime.now());
        return approvalRepository.save(request);
    }

    public ApprovalRequest reject(UUID requestId, String approverId) {
        ApprovalRequest request = approvalRepository.findById(requestId).orElseThrow();
        request.setStatus(ApprovalRequest.ApprovalStatus.REJECTED);
        request.setApprovedBy(approverId);
        request.setResolvedAt(LocalDateTime.now());
        return approvalRepository.save(request);
    }

    // Write action이 필요한 경우 자동 승인 요청
    public ApprovalRequest requiresApproval(String requestType) {
        return switch (requestType) {
            case "FAQ_PUBLISH", "COMPENSATION_GRANT", "REFUND_CREATE", "COUPON_ISSUE", "ADDRESS_CHANGE" -> {
                ApprovalRequest req = new ApprovalRequest();
                req.setRequestType(requestType);
                req.setStatus(ApprovalRequest.ApprovalStatus.PENDING);
                yield req;
            }
            default -> null;
        };
    }
}
