package com.aics.backend.tenant.repository;

import com.aics.backend.tenant.entity.TenantSetting;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface TenantSettingRepository extends JpaRepository<TenantSetting, String> {
    Optional<TenantSetting> findByTenantId(String tenantId);
}