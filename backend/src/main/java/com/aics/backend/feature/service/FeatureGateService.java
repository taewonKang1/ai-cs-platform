package com.aics.backend.feature.service;

import com.aics.backend.feature.entity.TenantFeature;
import com.aics.backend.feature.repository.TenantFeatureRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.util.UUID;

@Service
public class FeatureGateService {

    private static final Logger log = LoggerFactory.getLogger(FeatureGateService.class);
    private static final String FEATURE_CACHE_PREFIX = "feature:";

    private final TenantFeatureRepository featureRepository;
    private final StringRedisTemplate redisTemplate;
    private final Duration featureCacheTtl;

    public FeatureGateService(TenantFeatureRepository featureRepository,
                              StringRedisTemplate redisTemplate,
                              @Value("${aics.cache.feature-flag-ttl-seconds:300}") long featureCacheTtlSeconds) {
        this.featureRepository = featureRepository;
        this.redisTemplate = redisTemplate;
        this.featureCacheTtl = Duration.ofSeconds(featureCacheTtlSeconds);
    }

    public boolean isFeatureEnabled(UUID tenantId, String featureName) {
        String cacheKey = cacheKey(tenantId, featureName);
        Boolean cached = readCachedFeatureFlag(cacheKey);
        if (cached != null) {
            return cached;
        }

        boolean enabled = featureRepository.findByTenantIdAndFeatureName(tenantId, featureName)
                .map(TenantFeature::getEnabled)
                .orElse(isDefaultEnabled(featureName));
        cacheFeatureFlag(cacheKey, enabled);
        return enabled;
    }

    private boolean isDefaultEnabled(String featureName) {
        return switch (featureName) {
            case "PII_SHIELD", "TRIAGE", "RAG_ANSWER", "HANDOFF_SUMMARY", "AUDIT_LOG" -> true;
            case "COMPENSATION_AGENT", "NAVER_TALKTALK", "KAKAO_CONSULTTALK", "AUTO_LEARNING" -> false;
            default -> false;
        };
    }

    public void enableFeature(UUID tenantId, String featureName) {
        var feature = featureRepository.findByTenantIdAndFeatureName(tenantId, featureName)
                .orElse(new TenantFeature());
        feature.setTenantId(tenantId);
        feature.setFeatureName(featureName);
        feature.setEnabled(true);
        featureRepository.save(feature);
        cacheFeatureFlag(cacheKey(tenantId, featureName), true);
    }

    public void disableFeature(UUID tenantId, String featureName) {
        var feature = featureRepository.findByTenantIdAndFeatureName(tenantId, featureName)
                .orElse(new TenantFeature());
        feature.setTenantId(tenantId);
        feature.setFeatureName(featureName);
        feature.setEnabled(false);
        featureRepository.save(feature);
        cacheFeatureFlag(cacheKey(tenantId, featureName), false);
    }

    private Boolean readCachedFeatureFlag(String cacheKey) {
        try {
            String value = redisTemplate.opsForValue().get(cacheKey);
            return value == null ? null : Boolean.parseBoolean(value);
        } catch (RuntimeException e) {
            log.warn("Redis feature flag cache read failed; falling back to database.", e);
            return null;
        }
    }

    private void cacheFeatureFlag(String cacheKey, boolean enabled) {
        try {
            redisTemplate.opsForValue().set(cacheKey, Boolean.toString(enabled), featureCacheTtl);
        } catch (RuntimeException e) {
            log.warn("Redis feature flag cache write failed.", e);
        }
    }

    private String cacheKey(UUID tenantId, String featureName) {
        return FEATURE_CACHE_PREFIX + tenantId + ":" + featureName;
    }
}
