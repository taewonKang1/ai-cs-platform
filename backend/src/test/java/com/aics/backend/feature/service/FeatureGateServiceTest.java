package com.aics.backend.feature.service;

import com.aics.backend.feature.entity.TenantFeature;
import com.aics.backend.feature.repository.TenantFeatureRepository;
import org.junit.jupiter.api.Test;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.ValueOperations;

import java.time.Duration;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class FeatureGateServiceTest {

    private static final UUID TENANT_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");

    private final TenantFeatureRepository repository = mock(TenantFeatureRepository.class);
    private final StringRedisTemplate redisTemplate = mock(StringRedisTemplate.class);
    private final ValueOperations<String, String> valueOperations = mock(ValueOperations.class);
    private final FeatureGateService service = new FeatureGateService(repository, redisTemplate, 300);

    @Test
    void isFeatureEnabledUsesCachedFlagBeforeDatabase() {
        when(redisTemplate.opsForValue()).thenReturn(valueOperations);
        when(valueOperations.get("feature:" + TENANT_ID + ":RAG_ANSWER")).thenReturn("false");

        boolean enabled = service.isFeatureEnabled(TENANT_ID, "RAG_ANSWER");

        assertThat(enabled).isFalse();
        verify(repository, never()).findByTenantIdAndFeatureName(TENANT_ID, "RAG_ANSWER");
    }

    @Test
    void isFeatureEnabledCachesDatabaseResult() {
        TenantFeature feature = new TenantFeature();
        feature.setTenantId(TENANT_ID);
        feature.setFeatureName("RAG_ANSWER");
        feature.setEnabled(true);

        when(redisTemplate.opsForValue()).thenReturn(valueOperations);
        when(valueOperations.get(anyString())).thenReturn(null);
        when(repository.findByTenantIdAndFeatureName(TENANT_ID, "RAG_ANSWER")).thenReturn(Optional.of(feature));

        boolean enabled = service.isFeatureEnabled(TENANT_ID, "RAG_ANSWER");

        assertThat(enabled).isTrue();
        verify(valueOperations).set("feature:" + TENANT_ID + ":RAG_ANSWER", "true", Duration.ofSeconds(300));
    }

    @Test
    void enableFeatureWritesThroughCache() {
        when(redisTemplate.opsForValue()).thenReturn(valueOperations);
        when(repository.findByTenantIdAndFeatureName(TENANT_ID, "PII_SHIELD")).thenReturn(Optional.empty());

        service.enableFeature(TENANT_ID, "PII_SHIELD");

        verify(repository).save(org.mockito.ArgumentMatchers.any(TenantFeature.class));
        verify(valueOperations).set(eq("feature:" + TENANT_ID + ":PII_SHIELD"), eq("true"), eq(Duration.ofSeconds(300)));
    }
}
