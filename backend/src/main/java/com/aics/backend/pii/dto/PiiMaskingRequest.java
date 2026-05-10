package com.aics.backend.pii.dto;

public record PiiMaskingRequest(
        String traceId,
        String tenantId,
        String text,
        String language
) {
}