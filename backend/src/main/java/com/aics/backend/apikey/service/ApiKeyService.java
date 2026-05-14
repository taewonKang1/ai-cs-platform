package com.aics.backend.apikey.service;

import com.aics.backend.apikey.entity.TenantApiKey;
import com.aics.backend.apikey.repository.TenantApiKeyRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Duration;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
public class ApiKeyService {

    private static final Logger log = LoggerFactory.getLogger(ApiKeyService.class);
    private static final String ACTIVE_API_KEY_CACHE_PREFIX = "apikey:active:";
    private static final String CACHE_SEPARATOR = "|";

    private final TenantApiKeyRepository apiKeyRepository;
    private final StringRedisTemplate redisTemplate;
    private final Duration apiKeyCacheTtl;

    public ApiKeyService(TenantApiKeyRepository apiKeyRepository,
                         StringRedisTemplate redisTemplate,
                         @Value("${aics.cache.api-key-ttl-seconds:300}") long apiKeyCacheTtlSeconds) {
        this.apiKeyRepository = apiKeyRepository;
        this.redisTemplate = redisTemplate;
        this.apiKeyCacheTtl = Duration.ofSeconds(apiKeyCacheTtlSeconds);
    }

    public TenantApiKey createApiKey(UUID tenantId, String rawApiKey) {
        String hash = hashApiKey(rawApiKey);
        Optional<TenantApiKey> existingActiveKey = apiKeyRepository.findByTenantIdAndApiKeyHashOrderByCreatedAtDesc(tenantId, hash).stream()
                .filter(key -> key.getStatus() == TenantApiKey.ApiKeyStatus.ACTIVE)
                .findFirst();
        if (existingActiveKey.isPresent()) {
            cacheActiveApiKey(hash, existingActiveKey.get());
            return existingActiveKey.get();
        }

        TenantApiKey apiKey = new TenantApiKey();
        apiKey.setTenantId(tenantId);
        apiKey.setApiKeyHash(hash);
        apiKey.setStatus(TenantApiKey.ApiKeyStatus.ACTIVE);
        apiKey.setCreatedAt(LocalDateTime.now());
        TenantApiKey saved = apiKeyRepository.save(apiKey);
        cacheActiveApiKey(hash, saved);
        return saved;
    }

    public List<TenantApiKey> getApiKeys(UUID tenantId) {
        return apiKeyRepository.findByTenantId(tenantId);
    }

    public Optional<TenantApiKey> validateApiKey(String rawApiKey) {
        String hash = hashApiKey(rawApiKey);
        Optional<TenantApiKey> activeApiKey = apiKeyRepository.findByApiKeyHashOrderByCreatedAtDesc(hash).stream()
                .filter(key -> key.getStatus() == TenantApiKey.ApiKeyStatus.ACTIVE)
                .findFirst();
        activeApiKey.ifPresent(key -> cacheActiveApiKey(hash, key));
        return activeApiKey;
    }

    public Optional<TenantApiKey> validateApiKey(UUID tenantId, String rawApiKey) {
        String hash = hashApiKey(rawApiKey);
        Optional<TenantApiKey> cached = readCachedActiveApiKey(tenantId, hash);
        if (cached.isPresent()) {
            return cached;
        }

        Optional<TenantApiKey> activeApiKey = apiKeyRepository.findByTenantIdAndApiKeyHashOrderByCreatedAtDesc(tenantId, hash).stream()
                .filter(key -> key.getStatus() == TenantApiKey.ApiKeyStatus.ACTIVE)
                .findFirst();
        activeApiKey.ifPresent(key -> cacheActiveApiKey(hash, key));
        return activeApiKey;
    }

    public TenantApiKey suspendApiKey(UUID apiKeyId, String reason) {
        TenantApiKey apiKey = apiKeyRepository.findById(apiKeyId).orElseThrow();
        apiKey.setStatus(TenantApiKey.ApiKeyStatus.SUSPENDED);
        apiKey.setSuspendedReason(reason);
        apiKey.setSuspendedAt(LocalDateTime.now());
        TenantApiKey saved = apiKeyRepository.save(apiKey);
        evictActiveApiKey(apiKey.getTenantId(), apiKey.getApiKeyHash());
        return saved;
    }

    public TenantApiKey revokeApiKey(UUID apiKeyId) {
        TenantApiKey apiKey = apiKeyRepository.findById(apiKeyId).orElseThrow();
        apiKey.setStatus(TenantApiKey.ApiKeyStatus.REVOKED);
        apiKey.setRevokedAt(LocalDateTime.now());
        TenantApiKey saved = apiKeyRepository.save(apiKey);
        evictActiveApiKey(apiKey.getTenantId(), apiKey.getApiKeyHash());
        return saved;
    }

    public String fingerprintApiKey(String rawApiKey) {
        return hashApiKey(rawApiKey);
    }

    private Optional<TenantApiKey> readCachedActiveApiKey(UUID tenantId, String apiKeyHash) {
        try {
            String value = redisTemplate.opsForValue().get(activeApiKeyCacheKey(tenantId, apiKeyHash));
            if (value == null || value.isBlank()) {
                return Optional.empty();
            }

            String[] parts = value.split("\\" + CACHE_SEPARATOR, 2);
            if (parts.length != 2) {
                evictActiveApiKey(tenantId, apiKeyHash);
                return Optional.empty();
            }

            TenantApiKey apiKey = new TenantApiKey();
            apiKey.setId(UUID.fromString(parts[0]));
            apiKey.setTenantId(UUID.fromString(parts[1]));
            if (!tenantId.equals(apiKey.getTenantId())) {
                evictActiveApiKey(tenantId, apiKeyHash);
                return Optional.empty();
            }
            apiKey.setApiKeyHash(apiKeyHash);
            apiKey.setStatus(TenantApiKey.ApiKeyStatus.ACTIVE);
            return Optional.of(apiKey);
        } catch (RuntimeException e) {
            log.warn("Redis API key cache read failed; falling back to database.", e);
            return Optional.empty();
        }
    }

    private void cacheActiveApiKey(String apiKeyHash, TenantApiKey apiKey) {
        if (apiKey.getId() == null || apiKey.getTenantId() == null) {
            return;
        }

        try {
            String value = apiKey.getId() + CACHE_SEPARATOR + apiKey.getTenantId();
            redisTemplate.opsForValue().set(activeApiKeyCacheKey(apiKey.getTenantId(), apiKeyHash), value, apiKeyCacheTtl);
        } catch (RuntimeException e) {
            log.warn("Redis API key cache write failed.", e);
        }
    }

    private void evictActiveApiKey(UUID tenantId, String apiKeyHash) {
        try {
            redisTemplate.delete(activeApiKeyCacheKey(tenantId, apiKeyHash));
        } catch (RuntimeException e) {
            log.warn("Redis API key cache eviction failed.", e);
        }
    }

    private String activeApiKeyCacheKey(UUID tenantId, String apiKeyHash) {
        return ACTIVE_API_KEY_CACHE_PREFIX + tenantId + CACHE_SEPARATOR + apiKeyHash;
    }

    private String hashApiKey(String rawApiKey) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] hash = md.digest(rawApiKey.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : hash) {
                sb.append(String.format("%02x", b));
            }
            return sb.toString();
        } catch (NoSuchAlgorithmException e) {
            throw new RuntimeException(e);
        }
    }
}
