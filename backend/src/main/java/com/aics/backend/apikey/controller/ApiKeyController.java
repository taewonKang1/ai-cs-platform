package com.aics.backend.apikey.controller;

import com.aics.backend.apikey.entity.TenantApiKey;
import com.aics.backend.apikey.service.ApiKeyService;
import com.aics.backend.global.response.ApiResponse;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/tenants/{tenantId}/api-keys")
public class ApiKeyController {

    private final ApiKeyService apiKeyService;

    public ApiKeyController(ApiKeyService apiKeyService) {
        this.apiKeyService = apiKeyService;
    }

    @PostMapping
    public ApiResponse<TenantApiKey> createApiKey(@PathVariable UUID tenantId, @RequestBody CreateApiKeyRequest request) {
        TenantApiKey apiKey = apiKeyService.createApiKey(tenantId, request.rawApiKey());
        return ApiResponse.success(apiKey);
    }

    @GetMapping
    public ApiResponse<List<TenantApiKey>> getApiKeys(@PathVariable UUID tenantId) {
        List<TenantApiKey> apiKeys = apiKeyService.getApiKeys(tenantId);
        return ApiResponse.success(apiKeys);
    }

    @PatchMapping("/{apiKeyId}/suspend")
    public ApiResponse<TenantApiKey> suspendApiKey(@PathVariable UUID apiKeyId, @RequestBody SuspendRequest request) {
        TenantApiKey apiKey = apiKeyService.suspendApiKey(apiKeyId, request.reason());
        return ApiResponse.success(apiKey);
    }

    @PatchMapping("/{apiKeyId}/revoke")
    public ApiResponse<Void> revokeApiKey(@PathVariable UUID apiKeyId) {
        apiKeyService.revokeApiKey(apiKeyId);
        return ApiResponse.success(null);
    }

    public record CreateApiKeyRequest(String rawApiKey) {}
    public record SuspendRequest(String reason) {}
}
