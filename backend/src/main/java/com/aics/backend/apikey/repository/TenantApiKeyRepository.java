package com.aics.backend.apikey.repository;

import com.aics.backend.apikey.entity.TenantApiKey;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface TenantApiKeyRepository extends JpaRepository<TenantApiKey, String> {
    List<TenantApiKey> findByTenantId(String tenantId);
    Optional<TenantApiKey> findByApiKeyHash(String apiKeyHash);
}