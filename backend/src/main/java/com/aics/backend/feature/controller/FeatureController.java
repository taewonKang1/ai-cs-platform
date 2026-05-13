package com.aics.backend.feature.controller;

import com.aics.backend.feature.service.FeatureGateService;
import com.aics.backend.global.response.ApiResponse;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/tenants/{tenantId}/features")
public class FeatureController {

    private static final List<FeatureDescriptor> FEATURE_DESCRIPTORS = List.of(
            new FeatureDescriptor("PII_SHIELD", "PII Shield", true),
            new FeatureDescriptor("TRIAGE", "Basic Triage", true),
            new FeatureDescriptor("RAG_ANSWER", "RAG Answer", false),
            new FeatureDescriptor("HANDOFF_SUMMARY", "Handoff Summary", true),
            new FeatureDescriptor("AUDIT_LOG", "Audit Log", true),
            new FeatureDescriptor("COMPENSATION_AGENT", "Compensation Agent", false),
            new FeatureDescriptor("KNOWLEDGE_GROWTH", "Knowledge Growth", false),
            new FeatureDescriptor("AUTO_LEARNING", "Auto Learning Candidate", false),
            new FeatureDescriptor("NAVER_TALKTALK", "Naver TalkTalk", false),
            new FeatureDescriptor("KAKAO_CONSULTTALK", "Kakao Consulttalk", false)
    );

    private final FeatureGateService featureGateService;

    public FeatureController(FeatureGateService featureGateService) {
        this.featureGateService = featureGateService;
    }

    @GetMapping
    public ApiResponse<List<FeatureResponse>> getFeatures(@PathVariable UUID tenantId) {
        List<FeatureResponse> features = FEATURE_DESCRIPTORS.stream()
                .map(feature -> new FeatureResponse(
                        feature.name(),
                        feature.label(),
                        feature.required(),
                        featureGateService.isFeatureEnabled(tenantId, feature.name())
                ))
                .toList();
        return ApiResponse.success(features);
    }

    @PatchMapping("/{featureName}")
    public ApiResponse<FeatureResponse> updateFeature(@PathVariable UUID tenantId,
                                                      @PathVariable String featureName,
                                                      @RequestBody UpdateFeatureRequest request) {
        FeatureDescriptor descriptor = FEATURE_DESCRIPTORS.stream()
                .filter(feature -> feature.name().equals(featureName))
                .findFirst()
                .orElse(new FeatureDescriptor(featureName, featureName, false));

        if (descriptor.required() || request.enabled()) {
            featureGateService.enableFeature(tenantId, featureName);
        } else {
            featureGateService.disableFeature(tenantId, featureName);
        }

        boolean enabled = featureGateService.isFeatureEnabled(tenantId, featureName);
        return ApiResponse.success(new FeatureResponse(featureName, descriptor.label(), descriptor.required(), enabled));
    }

    private record FeatureDescriptor(String name, String label, boolean required) {}
    public record FeatureResponse(String name, String label, boolean required, boolean enabled) {}
    public record UpdateFeatureRequest(boolean enabled) {}
}
