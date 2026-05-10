package com.aics.backend.pii.service;

import com.aics.backend.pii.client.PiiMaskingClient;
import com.aics.backend.pii.dto.PiiMaskingRequest;
import com.aics.backend.pii.dto.PiiMaskingResponse;
import org.springframework.stereotype.Service;

@Service
public class PiiService {

    private final PiiMaskingClient piiMaskingClient;

    public PiiService(PiiMaskingClient piiMaskingClient) {
        this.piiMaskingClient = piiMaskingClient;
    }

    public PiiMaskingResponse maskText(String traceId, String tenantId, String text) {
        PiiMaskingRequest request = new PiiMaskingRequest(traceId, tenantId, text, "ko");
        return piiMaskingClient.mask(request);
    }
}