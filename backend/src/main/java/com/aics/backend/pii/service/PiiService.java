package com.aics.backend.pii.service;

import com.aics.backend.pii.client.PiiMaskingClient;
import com.aics.backend.pii.dto.PiiCustomPatternDto;
import com.aics.backend.pii.dto.PiiMaskingRequest;
import com.aics.backend.pii.dto.PiiMaskingResponse;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;
import java.util.UUID;

@Service
public class PiiService {

    private final PiiMaskingClient piiMaskingClient;

    public PiiService(PiiMaskingClient piiMaskingClient) {
        this.piiMaskingClient = piiMaskingClient;
    }

    public PiiMaskingResponse maskText(String traceId, UUID tenantId, String text) {
        return maskText(traceId, tenantId, text, List.of(), Map.of());
    }

    public PiiMaskingResponse maskText(String traceId, UUID tenantId, String text,
                                       List<PiiCustomPatternDto> customPatterns,
                                       Map<String, Object> options) {
        PiiMaskingRequest request = new PiiMaskingRequest(traceId, tenantId.toString(), text, "ko", customPatterns, options);
        PiiMaskingResponse response = piiMaskingClient.mask(request);
        if (response == null) {
            throw new PiiMaskingException("PII service returned an empty response");
        }
        return response;
    }

    public static class PiiMaskingException extends RuntimeException {
        public PiiMaskingException(String message) {
            super(message);
        }
    }
}
