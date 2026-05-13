package com.aics.backend.pii.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.NotBlank;

import java.util.List;
import java.util.Map;

public record PiiMaskingRequest(
        @JsonProperty("trace_id")
        @NotBlank
        String traceId,

        @JsonProperty("tenant_id")
        @NotBlank
        String tenantId,

        @JsonProperty("text")
        @NotBlank
        String text,

        @JsonProperty("language")
        String language,

        @JsonProperty("custom_patterns")
        List<PiiCustomPatternDto> customPatterns,

        @JsonProperty("options")
        Map<String, Object> options
) {
    public PiiMaskingRequest {
        language = (language == null || language.isBlank()) ? "ko" : language;
        customPatterns = customPatterns == null ? List.of() : List.copyOf(customPatterns);
        options = options == null ? Map.of() : Map.copyOf(options);
    }

    public PiiMaskingRequest(String traceId, String tenantId, String text, String language) {
        this(traceId, tenantId, text, language, List.of(), Map.of());
    }
}
