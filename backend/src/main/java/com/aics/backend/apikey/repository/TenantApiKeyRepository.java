package com.aics.backend.apikey.repository;

import com.aics.backend.apikey.entity.TenantApiKey;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface TenantApiKeyRepository extends JpaRepository<TenantApiKey, UUID> {
    List<TenantApiKey> findByTenantId(UUID tenantId);
    List<TenantApiKey> findByApiKeyHashOrderByCreatedAtDesc(String apiKeyHash);
    List<TenantApiKey> findByTenantIdAndApiKeyHashOrderByCreatedAtDesc(UUID tenantId, String apiKeyHash);
}
