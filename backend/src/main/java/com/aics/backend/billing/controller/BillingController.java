package com.aics.backend.billing.controller;

import com.aics.backend.billing.entity.CreditLedger;
import com.aics.backend.billing.entity.TenantCreditBalance;
import com.aics.backend.billing.service.BillingService;
import com.aics.backend.global.response.ApiResponse;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/billing")
public class BillingController {

    private final BillingService billingService;

    public BillingController(BillingService billingService) {
        this.billingService = billingService;
    }

    @GetMapping("/credits/{tenantId}")
    public ApiResponse<TenantCreditBalance> getCredits(@PathVariable UUID tenantId) {
        return billingService.getBalance(tenantId)
                .map(ApiResponse::success)
                .orElse(ApiResponse.error("Credit balance not found"));
    }

    @PostMapping("/credits/{tenantId}/initialize")
    public ApiResponse<TenantCreditBalance> initializeCredits(@PathVariable UUID tenantId,
                                                             @RequestBody InitializeCreditsRequest request) {
        TenantCreditBalance balance = billingService.initializeBalance(tenantId, request.planId(), request.includedCredits());
        return ApiResponse.success(balance);
    }

    @GetMapping("/ledger/{tenantId}")
    public ApiResponse<List<CreditLedger>> getLedger(@PathVariable UUID tenantId) {
        return ApiResponse.success(billingService.getLedger(tenantId));
    }

    public record InitializeCreditsRequest(String planId, BigDecimal includedCredits) {}
}
