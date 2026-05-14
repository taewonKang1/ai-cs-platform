package com.aics.backend.billing.repository;

import com.aics.backend.billing.entity.TenantCreditBalance;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.Optional;
import java.util.UUID;

public interface TenantCreditBalanceRepository extends JpaRepository<TenantCreditBalance, UUID> {
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select balance from TenantCreditBalance balance where balance.tenantId = :tenantId")
    Optional<TenantCreditBalance> findByTenantIdForUpdate(@Param("tenantId") UUID tenantId);
}
