package com.aics.backend.tenant.service;

import com.aics.backend.tenant.entity.Tenant;
import com.aics.backend.tenant.entity.TenantSetting;
import com.aics.backend.tenant.repository.TenantRepository;
import com.aics.backend.tenant.repository.TenantSettingRepository;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.Optional;

@Service
public class TenantService {

    private final TenantRepository tenantRepository;
    private final TenantSettingRepository tenantSettingRepository;

    public TenantService(TenantRepository tenantRepository, TenantSettingRepository tenantSettingRepository) {
        this.tenantRepository = tenantRepository;
        this.tenantSettingRepository = tenantSettingRepository;
    }

    public Tenant createTenant(String name, String businessType, String plan) {
        Tenant tenant = new Tenant();
        tenant.setName(name);
        tenant.setBusinessType(businessType);
        tenant.setPlan(plan);
        tenant.setStatus(Tenant.TenantStatus.ACTIVE);
        tenant.setCreatedAt(LocalDateTime.now());
        tenant.setUpdatedAt(LocalDateTime.now());
        return tenantRepository.save(tenant);
    }

    public Optional<Tenant> getTenant(String tenantId) {
        return tenantRepository.findById(tenantId);
    }

    public Tenant updateTenantStatus(String tenantId, Tenant.TenantStatus status) {
        Tenant tenant = tenantRepository.findById(tenantId).orElseThrow();
        tenant.setStatus(status);
        tenant.setUpdatedAt(LocalDateTime.now());
        return tenantRepository.save(tenant);
    }

    public TenantSetting getTenantSettings(String tenantId) {
        return tenantSettingRepository.findByTenantId(tenantId).orElseGet(() -> createDefaultSettings(tenantId));
    }

    public TenantSetting updateTenantSettings(String tenantId, TenantSetting settings) {
        TenantSetting existing = tenantSettingRepository.findByTenantId(tenantId).orElseGet(() -> createDefaultSettings(tenantId));
        existing.setDefaultLocale(settings.getDefaultLocale());
        existing.setTimezone(settings.getTimezone());
        existing.setRawRetentionDays(settings.getRawRetentionDays());
        existing.setHandoffEnabled(settings.getHandoffEnabled());
        existing.setAutoLearningEnabled(settings.getAutoLearningEnabled());
        existing.setUpdatedAt(LocalDateTime.now());
        return tenantSettingRepository.save(existing);
    }

    private TenantSetting createDefaultSettings(String tenantId) {
        TenantSetting settings = new TenantSetting();
        settings.setTenantId(tenantId);
        settings.setDefaultLocale("ko-KR");
        settings.setTimezone("Asia/Seoul");
        settings.setRawRetentionDays(30);
        settings.setHandoffEnabled(true);
        settings.setAutoLearningEnabled(false);
        settings.setCreatedAt(LocalDateTime.now());
        settings.setUpdatedAt(LocalDateTime.now());
        return tenantSettingRepository.save(settings);
    }
}