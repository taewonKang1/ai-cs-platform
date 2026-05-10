package com.aics.backend.apikey.service;

import com.aics.backend.apikey.entity.TenantApiKey;
import com.aics.backend.apikey.repository.TenantApiKeyRepository;
import org.springframework.stereotype.Service;

import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

@Service
public class ApiKeyService {

    private final TenantApiKeyRepository apiKeyRepository;

    public ApiKeyService(TenantApiKeyRepository apiKeyRepository) {
        this.apiKeyRepository = apiKeyRepository;
    }

    public TenantApiKey createApiKey(String tenantId, String rawApiKey) {
        String hash = hashApiKey(rawApiKey);
        TenantApiKey apiKey = new TenantApiKey();
        apiKey.setTenantId(tenantId);
        apiKey.setApiKeyHash(hash);
        apiKey.setStatus(TenantApiKey.ApiKeyStatus.ACTIVE);
        apiKey.setCreatedAt(LocalDateTime.now());
        return apiKeyRepository.save(apiKey);
    }

    public List<TenantApiKey> getApiKeys(String tenantId) {
        return apiKeyRepository.findByTenantId(tenantId);
    }

    public Optional<TenantApiKey> validateApiKey(String rawApiKey) {
        String hash = hashApiKey(rawApiKey);
        return apiKeyRepository.findByApiKeyHash(hash)
                .filter(key -> key.getStatus() == TenantApiKey.ApiKeyStatus.ACTIVE);
    }

    public TenantApiKey suspendApiKey(String apiKeyId, String reason) {
        TenantApiKey apiKey = apiKeyRepository.findById(apiKeyId).orElseThrow();
        apiKey.setStatus(TenantApiKey.ApiKeyStatus.SUSPENDED);
        apiKey.setSuspendedReason(reason);
        apiKey.setSuspendedAt(LocalDateTime.now());
        return apiKeyRepository.save(apiKey);
    }

    public TenantApiKey revokeApiKey(String apiKeyId) {
        TenantApiKey apiKey = apiKeyRepository.findById(apiKeyId).orElseThrow();
        apiKey.setStatus(TenantApiKey.ApiKeyStatus.REVOKED);
        apiKey.setRevokedAt(LocalDateTime.now());
        return apiKeyRepository.save(apiKey);
    }

    private String hashApiKey(String rawApiKey) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] hash = md.digest(rawApiKey.getBytes());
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