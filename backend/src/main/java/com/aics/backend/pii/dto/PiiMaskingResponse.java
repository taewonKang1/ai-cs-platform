package com.aics.backend.pii.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.List;

@JsonIgnoreProperties(ignoreUnknown = true)
public record PiiMaskingResponse(
        @JsonProperty("trace_id")
        String traceId,

        @JsonProperty("masked_text")
        String maskedText,

        @JsonProperty("has_pii")
        boolean hasPii,

        @JsonProperty("risk_level")
        String riskLevel,

        @JsonProperty("entities")
        List<PiiEntityDto> entities,

        @JsonProperty("failed_closed")
        boolean failedClosed,

        @JsonProperty("residual_entities")
        List<PiiEntityDto> residualEntities
) {
    public PiiMaskingResponse {
        entities = entities == null ? List.of() : List.copyOf(entities);
        residualEntities = residualEntities == null ? List.of() : List.copyOf(residualEntities);
    }
}
