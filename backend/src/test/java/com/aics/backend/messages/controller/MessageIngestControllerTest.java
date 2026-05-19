package com.aics.backend.messages.controller;

import com.aics.backend.agent.service.AgentExecutionService;
import com.aics.backend.agent.dto.AgentExecuteResponse;
import com.aics.backend.apikey.entity.TenantApiKey;
import com.aics.backend.apikey.service.ApiKeyService;
import com.aics.backend.conversation.entity.Conversation;
import com.aics.backend.conversation.entity.ConversationMessage;
import com.aics.backend.conversation.service.ConversationService;
import com.aics.backend.global.ratelimit.RateLimitExceededException;
import com.aics.backend.global.ratelimit.RateLimitResult;
import com.aics.backend.global.ratelimit.RateLimitService;
import com.aics.backend.global.response.ApiResponse;
import com.aics.backend.billing.service.BillingService;
import com.aics.backend.pii.dto.PiiMaskingResponse;
import com.aics.backend.pii.service.PiiService;
import com.aics.backend.tenant.entity.Tenant;
import com.aics.backend.tenant.service.TenantService;
import org.junit.jupiter.api.Test;

import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class MessageIngestControllerTest {

    private static final UUID TENANT_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
    private static final UUID CONVERSATION_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");

    private final ApiKeyService apiKeyService = mock(ApiKeyService.class);
    private final RateLimitService rateLimitService = mock(RateLimitService.class);
    private final PiiService piiService = mock(PiiService.class);
    private final ConversationService conversationService = mock(ConversationService.class);
    private final AgentExecutionService agentExecutionService = mock(AgentExecutionService.class);
    private final BillingService billingService = mock(BillingService.class);
    private final TenantService tenantService = mock(TenantService.class);

    private final MessageIngestController controller = new MessageIngestController(
            apiKeyService,
            rateLimitService,
            piiService,
            conversationService,
            agentExecutionService,
            billingService,
            tenantService
    );

    @Test
    void blocksAgentExecutionWhenPiiServiceFailsClosed() {
        String text = "제 번호는 공일공 일이삼사 오육칠팔입니다.";
        TenantApiKey apiKey = activeApiKey(TENANT_ID);
        Conversation conversation = conversation(CONVERSATION_ID);
        PiiMaskingResponse failedClosedResponse = new PiiMaskingResponse(
                "trace_1",
                "제 번호는 [PHONE_1]입니다.",
                true,
                "high",
                List.of(),
                true,
                List.of()
        );

        allowRateLimit();
        allowTenant();
        when(apiKeyService.validateApiKey(TENANT_ID, "api-key")).thenReturn(Optional.of(apiKey));
        when(conversationService.createConversationWithResult(TENANT_ID, "WEB", "external-1", "customer-1"))
                .thenReturn(new ConversationService.ConversationCreation(conversation, false));
        when(piiService.maskText(anyString(), eq(TENANT_ID), eq(text), isNull(), isNull()))
                .thenReturn(failedClosedResponse);
        when(conversationService.saveMessage(
                eq(CONVERSATION_ID),
                eq(ConversationMessage.SenderType.CUSTOMER),
                eq(text),
                eq("제 번호는 [PHONE_1]입니다."),
                eq(true),
                eq(0),
                eq(false)
        )).thenReturn(new ConversationMessage());

        ApiResponse<MessageIngestController.MessageIngestResponse> response = controller.ingest(request(text));

        assertThat(response.success()).isTrue();
        assertThat(response.data().status()).isEqualTo("HANDOFF");
        assertThat(response.data().reply().type()).isEqualTo("SAFE_HANDOFF");
        verify(conversationService).handoff(CONVERSATION_ID, "system");
        verifyNoInteractions(agentExecutionService);
    }

    @Test
    void blocksAgentExecutionWhenPiiServiceIsUnavailable() {
        String text = "연락처는 010-1234-5678입니다.";
        TenantApiKey apiKey = activeApiKey(TENANT_ID);
        Conversation conversation = conversation(CONVERSATION_ID);

        allowRateLimit();
        allowTenant();
        when(apiKeyService.validateApiKey(TENANT_ID, "api-key")).thenReturn(Optional.of(apiKey));
        when(conversationService.createConversationWithResult(TENANT_ID, "WEB", "external-1", "customer-1"))
                .thenReturn(new ConversationService.ConversationCreation(conversation, false));
        when(piiService.maskText(anyString(), eq(TENANT_ID), eq(text), isNull(), isNull()))
                .thenThrow(new RuntimeException("PII service unavailable"));
        ConversationMessage savedCustomerMessage = new ConversationMessage();
        savedCustomerMessage.setId(UUID.fromString("33333333-3333-3333-3333-333333333333"));
        when(conversationService.saveMessage(
                eq(CONVERSATION_ID),
                eq(ConversationMessage.SenderType.CUSTOMER),
                isNull(),
                anyString(),
                eq(true),
                eq(0),
                eq(false)
        )).thenReturn(savedCustomerMessage);

        ApiResponse<MessageIngestController.MessageIngestResponse> response = controller.ingest(request(text));

        assertThat(response.success()).isTrue();
        assertThat(response.data().status()).isEqualTo("HANDOFF");
        assertThat(response.data().reply().type()).isEqualTo("SAFE_HANDOFF");
        verify(conversationService).handoff(CONVERSATION_ID, "system");
        verify(conversationService).saveMessage(
                eq(CONVERSATION_ID),
                eq(ConversationMessage.SenderType.CUSTOMER),
                isNull(),
                anyString(),
                eq(true),
                eq(0),
                eq(false)
        );
        verifyNoInteractions(agentExecutionService);
    }

    @Test
    void rejectsMessageIngestWhenRateLimitExceeded() {
        allowTenant();
        when(apiKeyService.fingerprintApiKey("api-key")).thenReturn("hashed-api-key");
        when(rateLimitService.consumeMessageIngest("api-key:" + TENANT_ID + ":hashed-api-key"))
                .thenReturn(RateLimitResult.denied(60, 0, Duration.ofSeconds(5)));

        assertThatThrownBy(() -> controller.ingest(request("안녕하세요")))
                .isInstanceOf(RateLimitExceededException.class)
                .hasMessage("Message ingest rate limit exceeded");

        verify(apiKeyService, never()).validateApiKey(TENANT_ID, "api-key");
        verifyNoInteractions(piiService, conversationService, agentExecutionService);
    }

    @Test
    void handsOffNewConversationWhenCreditIsExhausted() {
        String text = "환불 가능한가요?";
        TenantApiKey apiKey = activeApiKey(TENANT_ID);
        Conversation conversation = conversation(CONVERSATION_ID);
        PiiMaskingResponse piiResponse = cleanPiiResponse(text);

        allowRateLimit();
        allowTenant();
        when(apiKeyService.validateApiKey(TENANT_ID, "api-key")).thenReturn(Optional.of(apiKey));
        when(conversationService.createConversationWithResult(TENANT_ID, "WEB", "external-1", "customer-1"))
                .thenReturn(new ConversationService.ConversationCreation(conversation, true));
        when(piiService.maskText(anyString(), eq(TENANT_ID), eq(text), isNull(), isNull()))
                .thenReturn(piiResponse);
        when(conversationService.saveMessage(
                eq(CONVERSATION_ID),
                eq(ConversationMessage.SenderType.CUSTOMER),
                eq(text),
                eq(text),
                eq(false),
                eq(0),
                eq(false)
        )).thenReturn(new ConversationMessage());
        when(billingService.isCreditExhausted(TENANT_ID)).thenReturn(true);

        ApiResponse<MessageIngestController.MessageIngestResponse> response = controller.ingest(request(text));

        assertThat(response.success()).isTrue();
        assertThat(response.data().status()).isEqualTo("HANDOFF");
        assertThat(response.data().reply().type()).isEqualTo("CREDIT_EXHAUSTED_HANDOFF");
        verify(conversationService).handoff(CONVERSATION_ID, "system");
        verify(agentExecutionService, never()).executeSafely(anyString(), eq(TENANT_ID), eq(CONVERSATION_ID), anyString());
    }

    @Test
    void allowsExistingConversationToFinishWhenCreditIsExhausted() {
        String text = "환불 가능한가요?";
        String aiReply = "환불 정책을 확인해드릴게요.";
        TenantApiKey apiKey = activeApiKey(TENANT_ID);
        Conversation conversation = conversation(CONVERSATION_ID);
        conversation.setStatus(Conversation.ConversationStatus.OPEN);

        allowRateLimit();
        allowTenant();
        when(apiKeyService.validateApiKey(TENANT_ID, "api-key")).thenReturn(Optional.of(apiKey));
        when(conversationService.createConversationWithResult(TENANT_ID, "WEB", "external-1", "customer-1"))
                .thenReturn(new ConversationService.ConversationCreation(conversation, false));
        when(piiService.maskText(anyString(), eq(TENANT_ID), eq(text), isNull(), isNull()))
                .thenReturn(cleanPiiResponse(text));
        when(conversationService.saveMessage(
                eq(CONVERSATION_ID),
                eq(ConversationMessage.SenderType.CUSTOMER),
                eq(text),
                eq(text),
                eq(false),
                eq(0),
                eq(false)
        )).thenReturn(new ConversationMessage());
        when(billingService.isCreditExhausted(TENANT_ID)).thenReturn(true);
        when(agentExecutionService.executeSafely(anyString(), eq(TENANT_ID), eq(CONVERSATION_ID), eq(text)))
                .thenReturn(new AgentExecuteResponse(
                        "trace",
                        "REFUND_POLICY",
                        "LOW",
                        "MEDIUM",
                        true,
                        false,
                        aiReply,
                        List.of(),
                        List.of(),
                        Map.of()
                ));
        when(piiService.maskText(anyString(), eq(TENANT_ID), eq(aiReply), isNull(), isNull()))
                .thenReturn(cleanPiiResponse(aiReply));
        when(conversationService.saveMessage(
                eq(CONVERSATION_ID),
                eq(ConversationMessage.SenderType.AI),
                eq(aiReply),
                eq(aiReply),
                eq(false),
                eq(0),
                eq(true)
        )).thenReturn(new ConversationMessage());

        ApiResponse<MessageIngestController.MessageIngestResponse> response = controller.ingest(request(text));

        assertThat(response.success()).isTrue();
        assertThat(response.data().status()).isEqualTo("PROCESSING");
        assertThat(response.data().reply().text()).isEqualTo(aiReply);
        verify(agentExecutionService).executeSafely(anyString(), eq(TENANT_ID), eq(CONVERSATION_ID), eq(text));
        verify(conversationService, never()).handoff(CONVERSATION_ID, "system");
    }

    @Test
    void recordsPendingNoticeWithoutRepeatingHandoffWhenConversationIsAlreadyHandoff() {
        String text = "추가 문의입니다.";
        TenantApiKey apiKey = activeApiKey(TENANT_ID);
        Conversation conversation = conversation(CONVERSATION_ID);
        conversation.setStatus(Conversation.ConversationStatus.HANDOFF);

        allowRateLimit();
        allowTenant();
        when(apiKeyService.validateApiKey(TENANT_ID, "api-key")).thenReturn(Optional.of(apiKey));
        when(conversationService.createConversationWithResult(TENANT_ID, "WEB", "external-1", "customer-1"))
                .thenReturn(new ConversationService.ConversationCreation(conversation, false));
        when(piiService.maskText(anyString(), eq(TENANT_ID), eq(text), isNull(), isNull()))
                .thenReturn(cleanPiiResponse(text));
        when(conversationService.saveMessage(
                eq(CONVERSATION_ID),
                eq(ConversationMessage.SenderType.CUSTOMER),
                eq(text),
                eq(text),
                eq(false),
                eq(0),
                eq(false)
        )).thenReturn(new ConversationMessage());

        ApiResponse<MessageIngestController.MessageIngestResponse> response = controller.ingest(request(text));

        assertThat(response.success()).isTrue();
        assertThat(response.data().status()).isEqualTo("HANDOFF");
        assertThat(response.data().reply().type()).isEqualTo("HUMAN_AGENT_PENDING");
        assertThat(response.data().reply().text()).contains("상담원");
        verify(conversationService, never()).handoff(CONVERSATION_ID, "system");
        verify(conversationService).saveMessage(
                eq(CONVERSATION_ID),
                eq(ConversationMessage.SenderType.ADMIN),
                anyString(),
                anyString(),
                eq(false),
                eq(0),
                eq(false)
        );
        verifyNoInteractions(agentExecutionService);
    }

    private MessageIngestController.MessageIngestRequest request(String text) {
        return new MessageIngestController.MessageIngestRequest(
                TENANT_ID.toString(),
                "WEB",
                "customer-1",
                "external-1",
                "api-key",
                new MessageIngestController.Message(text),
                null,
                null
        );
    }

    private void allowRateLimit() {
        when(apiKeyService.fingerprintApiKey("api-key")).thenReturn("hashed-api-key");
        when(rateLimitService.consumeMessageIngest("api-key:" + TENANT_ID + ":hashed-api-key"))
                .thenReturn(RateLimitResult.allowed(60, 59));
    }

    private void allowTenant() {
        Tenant tenant = new Tenant();
        tenant.setId(TENANT_ID);
        tenant.setStatus(Tenant.TenantStatus.ACTIVE);
        when(tenantService.getTenant(TENANT_ID)).thenReturn(Optional.of(tenant));
    }

    private PiiMaskingResponse cleanPiiResponse(String text) {
        return new PiiMaskingResponse(
                "trace_1",
                text,
                false,
                "low",
                List.of(),
                false,
                List.of()
        );
    }

    private TenantApiKey activeApiKey(UUID tenantId) {
        TenantApiKey apiKey = new TenantApiKey();
        apiKey.setTenantId(tenantId);
        apiKey.setStatus(TenantApiKey.ApiKeyStatus.ACTIVE);
        return apiKey;
    }

    private Conversation conversation(UUID id) {
        Conversation conversation = new Conversation();
        conversation.setId(id);
        return conversation;
    }
}
