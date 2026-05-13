package com.aics.backend.feature.repository;

import com.aics.backend.feature.entity.TenantFeature;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface TenantFeatureRepository extends JpaRepository<TenantFeature, UUID> {
    List<TenantFeature> findByTenantId(UUID tenantId);
    Optional<TenantFeature> findByTenantIdAndFeatureName(UUID tenantId, String featureName);
}
