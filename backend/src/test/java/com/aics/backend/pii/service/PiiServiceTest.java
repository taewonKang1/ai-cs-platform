package com.aics.backend.pii.service;

import com.aics.backend.pii.client.PiiMaskingClient;
import com.aics.backend.pii.dto.PiiMaskingResponse;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class PiiServiceTest {

    private static final UUID TENANT_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");

    private final PiiMaskingClient piiMaskingClient = mock(PiiMaskingClient.class);
    private final PiiService piiService = new PiiService(piiMaskingClient);

    @Test
    void supplementsKoreanNameMaskWhenExternalServiceMissesContextualName() {
        String text = "아 그리고 방금 강태원 이름으로 주문했어요 ! 수고하세요! 사장님!";
        when(piiMaskingClient.mask(any())).thenReturn(new PiiMaskingResponse(
                "trace_name",
                text,
                false,
                "low",
                List.of(),
                false,
                List.of()
        ));

        PiiMaskingResponse response = piiService.maskText("trace_name", TENANT_ID, text, List.of(), Map.of("mask_name", true));

        assertThat(response.maskedText()).isEqualTo("아 그리고 방금 [NAME_1] 이름으로 주문했어요 ! 수고하세요! 사장님!");
        assertThat(response.hasPii()).isTrue();
        assertThat(response.entities()).hasSize(1);
        assertThat(response.entities().getFirst().type()).isEqualTo("NAME");
        assertThat(response.entities().getFirst().value()).isEqualTo("강태원");
    }

    @Test
    void supplementsKoreanNameMaskWhenNameAppearsAfterOrdererLabel() {
        String text = "주문자는 강태원입니다.";
        when(piiMaskingClient.mask(any())).thenReturn(new PiiMaskingResponse(
                "trace_name",
                text,
                false,
                "low",
                List.of(),
                false,
                List.of()
        ));

        PiiMaskingResponse response = piiService.maskText("trace_name", TENANT_ID, text, List.of(), Map.of("mask_name", true));

        assertThat(response.maskedText()).isEqualTo("주문자는 [NAME_1]입니다.");
        assertThat(response.entities().getFirst().value()).isEqualTo("강태원");
    }

    @Test
    void respectsDisabledNameMaskOption() {
        String text = "주문자는 강태원입니다.";
        when(piiMaskingClient.mask(any())).thenReturn(new PiiMaskingResponse(
                "trace_name",
                text,
                false,
                "low",
                List.of(),
                false,
                List.of()
        ));

        PiiMaskingResponse response = piiService.maskText("trace_name", TENANT_ID, text, List.of(), Map.of("mask_name", false));

        assertThat(response.maskedText()).isEqualTo(text);
        assertThat(response.hasPii()).isFalse();
        assertThat(response.entities()).isEmpty();
    }
}
