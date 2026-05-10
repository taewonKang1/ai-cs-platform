package com.aics.backend.feature.service;

import com.aics.backend.feature.entity.TenantFeature;
import com.aics.backend.feature.repository.TenantFeatureRepository;
import org.springframework.stereotype.Service;

@Service
public class FeatureGateService {

    private final TenantFeatureRepository featureRepository;

    public FeatureGateService(TenantFeatureRepository featureRepository) {
        this.featureRepository = featureRepository;
    }

    public boolean isFeatureEnabled(String tenantId, String featureName) {
        return featureRepository.findByTenantIdAndFeatureName(tenantId, featureName)
                .map(TenantFeature::getEnabled)
                .orElse(isDefaultEnabled(featureName));
    }

    private boolean isDefaultEnabled(String featureName) {
        return switch (featureName) {
            case "PII_SHIELD", "TRIAGE", "RAG_ANSWER", "HANDOFF_SUMMARY", "AUDIT_LOG" -> true;
            case "COMPENSATION_AGENT", "NAVER_TALKTALK", "KAKAO_CONSULTTALK", "AUTO_LEARNING" -> false;
            default -> false;
        };
    }

    public void enableFeature(String tenantId, String featureName) {
        var feature = featureRepository.findByTenantIdAndFeatureName(tenantId, featureName)
                .orElse(new TenantFeature());
        feature.setTenantId(tenantId);
        feature.setFeatureName(featureName);
        feature.setEnabled(true);
        featureRepository.save(feature);
    }

    public void disableFeature(String tenantId, String featureName) {
        var feature = featureRepository.findByTenantIdAndFeatureName(tenantId, featureName)
                .orElse(new TenantFeature());
        feature.setTenantId(tenantId);
        feature.setFeatureName(featureName);
        feature.setEnabled(false);
        featureRepository.save(feature);
    }
}