package com.aics.backend.pii.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;

@JsonIgnoreProperties(ignoreUnknown = true)
public record PiiEntityDto(
        @JsonProperty("type")
        String type,

        @JsonProperty("value")
        String value,

        @JsonProperty("mask")
        String mask,

        @JsonProperty("start")
        Integer start,

        @JsonProperty("end")
        Integer end,

        @JsonProperty("confidence")
        double confidence,

        @JsonProperty("detector")
        String detector,

        @JsonProperty("stage")
        String stage,

        @JsonProperty("reason")
        String reason
) {
}
