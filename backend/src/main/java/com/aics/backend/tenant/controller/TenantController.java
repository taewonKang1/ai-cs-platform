package com.aics.backend.tenant.controller;

import com.aics.backend.global.response.ApiResponse;
import com.aics.backend.tenant.entity.Tenant;
import com.aics.backend.tenant.entity.TenantSetting;
import com.aics.backend.tenant.service.TenantService;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/tenants")
public class TenantController {

    private final TenantService tenantService;

    public TenantController(TenantService tenantService) {
        this.tenantService = tenantService;
    }

    @PostMapping
    public ApiResponse<Tenant> createTenant(@RequestBody CreateTenantRequest request) {
        Tenant tenant = tenantService.createTenant(request.name(), request.businessType(), request.plan());
        return ApiResponse.success(tenant);
    }

    @GetMapping
    public ApiResponse<List<Tenant>> getTenants() {
        return ApiResponse.success(tenantService.getTenants());
    }

    @GetMapping("/{tenantId}")
    public ApiResponse<Tenant> getTenant(@PathVariable UUID tenantId) {
        return tenantService.getTenant(tenantId)
                .map(ApiResponse::success)
                .orElse(ApiResponse.error("Tenant not found"));
    }

    @PatchMapping("/{tenantId}/status")
    public ApiResponse<Tenant> updateTenantStatus(@PathVariable UUID tenantId, @RequestBody UpdateStatusRequest request) {
        Tenant tenant = tenantService.updateTenantStatus(tenantId, request.status());
        return ApiResponse.success(tenant);
    }

    @DeleteMapping("/{tenantId}")
    public ApiResponse<Tenant> deleteTenant(@PathVariable UUID tenantId) {
        Tenant tenant = tenantService.deleteTenant(tenantId);
        return ApiResponse.success(tenant);
    }

    @GetMapping("/{tenantId}/settings")
    public ApiResponse<TenantSetting> getTenantSettings(@PathVariable UUID tenantId) {
        TenantSetting settings = tenantService.getTenantSettings(tenantId);
        return ApiResponse.success(settings);
    }

    @PatchMapping("/{tenantId}/settings")
    public ApiResponse<TenantSetting> updateTenantSettings(@PathVariable UUID tenantId, @RequestBody TenantSetting settings) {
        TenantSetting updated = tenantService.updateTenantSettings(tenantId, settings);
        return ApiResponse.success(updated);
    }

    public record CreateTenantRequest(String name, String businessType, String plan) {}
    public record UpdateStatusRequest(Tenant.TenantStatus status) {}
}
