package com.aics.backend.billing.controller;

import com.aics.backend.billing.entity.TenantCreditBalance;
import com.aics.backend.billing.service.BillingService;
import com.aics.backend.global.response.ApiResponse;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/billing")
public class BillingController {

    private final BillingService billingService;

    public BillingController(BillingService billingService) {
        this.billingService = billingService;
    }

    @GetMapping("/credits/{tenantId}")
    public ApiResponse<TenantCreditBalance> getCredits(@PathVariable String tenantId) {
        return billingService.getBalance(tenantId)
                .map(ApiResponse::success)
                .orElse(ApiResponse.error("Credit balance not found"));
    }
}