package com.aics.backend.apikey.service;

import com.aics.backend.apikey.entity.TenantApiKey;
import com.aics.backend.apikey.repository.TenantApiKeyRepository;
import org.junit.jupiter.api.Test;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.ValueOperations;

import java.time.Duration;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class ApiKeyServiceTest {

    private static final UUID API_KEY_ID = UUID.fromString("33333333-3333-3333-3333-333333333333");
    private static final UUID TENANT_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");

    private final TenantApiKeyRepository repository = mock(TenantApiKeyRepository.class);
    private final StringRedisTemplate redisTemplate = mock(StringRedisTemplate.class);
    private final ValueOperations<String, String> valueOperations = mock(ValueOperations.class);
    private final ApiKeyService service = new ApiKeyService(repository, redisTemplate, 300);

    @Test
    void validateApiKeyUsesCachedActiveApiKeyBeforeDatabase() {
        when(redisTemplate.opsForValue()).thenReturn(valueOperations);
        when(valueOperations.get(anyString())).thenReturn(API_KEY_ID + "|" + TENANT_ID);

        Optional<TenantApiKey> result = service.validateApiKey(TENANT_ID, "raw-api-key");

        assertThat(result).isPresent();
        assertThat(result.get().getId()).isEqualTo(API_KEY_ID);
        assertThat(result.get().getTenantId()).isEqualTo(TENANT_ID);
        assertThat(result.get().getStatus()).isEqualTo(TenantApiKey.ApiKeyStatus.ACTIVE);
        verify(repository, never()).findByTenantIdAndApiKeyHashOrderByCreatedAtDesc(eq(TENANT_ID), anyString());
    }

    @Test
    void validateApiKeyCachesDatabaseResult() {
        TenantApiKey activeApiKey = activeApiKey();
        when(redisTemplate.opsForValue()).thenReturn(valueOperations);
        when(valueOperations.get(anyString())).thenReturn(null);
        when(repository.findByTenantIdAndApiKeyHashOrderByCreatedAtDesc(eq(TENANT_ID), anyString())).thenReturn(List.of(activeApiKey));

        Optional<TenantApiKey> result = service.validateApiKey(TENANT_ID, "raw-api-key");

        assertThat(result).contains(activeApiKey);
        verify(valueOperations).set(anyString(), eq(API_KEY_ID + "|" + TENANT_ID), eq(Duration.ofSeconds(300)));
    }

    private TenantApiKey activeApiKey() {
        TenantApiKey apiKey = new TenantApiKey();
        apiKey.setId(API_KEY_ID);
        apiKey.setTenantId(TENANT_ID);
        apiKey.setApiKeyHash("hashed-api-key");
        apiKey.setStatus(TenantApiKey.ApiKeyStatus.ACTIVE);
        return apiKey;
    }
}
