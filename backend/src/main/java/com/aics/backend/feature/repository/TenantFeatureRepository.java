package com.aics.backend.feature.repository;

import com.aics.backend.feature.entity.TenantFeature;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface TenantFeatureRepository extends JpaRepository<TenantFeature, String> {
    List<TenantFeature> findByTenantId(String tenantId);
    Optional<TenantFeature> findByTenantIdAndFeatureName(String tenantId, String featureName);
}