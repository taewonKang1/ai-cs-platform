package com.aics.backend.approval.repository;

import com.aics.backend.approval.entity.ApprovalRequest;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface ApprovalRequestRepository extends JpaRepository<ApprovalRequest, UUID> {
    List<ApprovalRequest> findByTenantId(UUID tenantId);
    List<ApprovalRequest> findByStatus(ApprovalRequest.ApprovalStatus status);
}
