package com.aics.backend.billing.repository;

import com.aics.backend.billing.entity.TenantCreditBalance;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.UUID;

public interface TenantCreditBalanceRepository extends JpaRepository<TenantCreditBalance, UUID> {
}
