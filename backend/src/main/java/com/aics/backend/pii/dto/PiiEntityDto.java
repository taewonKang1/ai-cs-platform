package com.aics.backend.pii.dto;

public record PiiEntityDto(
        String type,
        String value,
        String mask,
        double confidence,
        String detector
) {
}