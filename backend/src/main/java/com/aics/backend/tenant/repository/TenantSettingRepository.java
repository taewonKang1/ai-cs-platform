package com.aics.backend.tenant.repository;

import com.aics.backend.tenant.entity.TenantSetting;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;
import java.util.UUID;

public interface TenantSettingRepository extends JpaRepository<TenantSetting, UUID> {
    Optional<TenantSetting> findByTenantId(UUID tenantId);
}
