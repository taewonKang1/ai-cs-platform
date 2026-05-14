package com.aics.backend.billing.repository;

import com.aics.backend.billing.entity.CreditLedger;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface CreditLedgerRepository extends JpaRepository<CreditLedger, UUID> {
    List<CreditLedger> findByTenantId(UUID tenantId);
    List<CreditLedger> findByTenantIdOrderByCreatedAtDesc(UUID tenantId);
    List<CreditLedger> findByConversationId(UUID conversationId);
}
