package com.aics.backend.pii.dto;

import java.util.List;

public record PiiMaskingResponse(
        String traceId,
        String maskedText,
        boolean hasPii,
        String riskLevel,
        List<PiiEntityDto> entities
) {
}