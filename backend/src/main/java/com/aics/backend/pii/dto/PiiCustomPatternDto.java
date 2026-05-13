package com.aics.backend.pii.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.NotBlank;

public record PiiCustomPatternDto(
        @JsonProperty("entity_type")
        @NotBlank
        String entityType,

        @JsonProperty("pattern")
        @NotBlank
        String pattern
) {
}
