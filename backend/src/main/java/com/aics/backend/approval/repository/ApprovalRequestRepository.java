package com.aics.backend.approval.repository;

import com.aics.backend.approval.entity.ApprovalRequest;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface ApprovalRequestRepository extends JpaRepository<ApprovalRequest, String> {
    List<ApprovalRequest> findByTenantId(String tenantId);
    List<ApprovalRequest> findByStatus(ApprovalRequest.ApprovalStatus status);
}