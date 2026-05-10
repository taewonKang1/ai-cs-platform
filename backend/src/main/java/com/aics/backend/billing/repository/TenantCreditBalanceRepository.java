package com.aics.backend.billing.repository;

import com.aics.backend.billing.entity.TenantCreditBalance;
import org.springframework.data.jpa.repository.JpaRepository;

public interface TenantCreditBalanceRepository extends JpaRepository<TenantCreditBalance, String> {
}