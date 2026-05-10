package com.aics.backend.billing.repository;

import com.aics.backend.billing.entity.CreditLedger;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface CreditLedgerRepository extends JpaRepository<CreditLedger, String> {
    List<CreditLedger> findByTenantId(String tenantId);
    List<CreditLedger> findByConversationId(String conversationId);
}