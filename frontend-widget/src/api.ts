import type { BackendEnvelope, ConversationMessage, MessageIngestResponse, WidgetConfig, WidgetTenant } from "./types";

export async function sendWidgetMessage(
  config: WidgetConfig,
  conversationId: string,
  text: string
): Promise<MessageIngestResponse> {
  const response = await fetch(`${config.backendUrl.replace(/\/$/, "")}/api/v1/messages/ingest`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      tenant_id: config.tenantId,
      channel: "WEB_CHAT",
      customer_id: config.customerId ?? getCustomerId(config.tenantId),
      conversation_id: conversationId,
      api_key: config.widgetKey,
      message: { text },
      custom_patterns: [
        {
          entity_type: "ORDER_ID",
          pattern: "[0-9]{8}-[0-9]{4}"
        }
      ],
      options: {
        mask_name: true,
        mask_phone: true,
        mask_email: true,
        mask_address: true,
        mask_order_id: true,
        mask_delivery_secret: true
      }
    })
  });

  const payload = (await response.json().catch(() => null)) as BackendEnvelope<MessageIngestResponse> | MessageIngestResponse | null;
  if (!response.ok) {
    throw new Error(extractError(payload) ?? `HTTP ${response.status}`);
  }

  if (payload && typeof payload === "object" && "success" in payload) {
    if (!payload.success || !payload.data) {
      throw new Error(payload.message ?? "Backend request failed");
    }
    return payload.data;
  }

  if (!payload) {
    throw new Error("Empty response from backend");
  }
  return payload as MessageIngestResponse;
}

export async function fetchConversationMessages(config: WidgetConfig, conversationId: string): Promise<ConversationMessage[]> {
  const response = await fetch(`${config.backendUrl.replace(/\/$/, "")}/api/v1/conversations/${conversationId}/messages`);
  const payload = (await response.json().catch(() => null)) as BackendEnvelope<ConversationMessage[]> | ConversationMessage[] | null;
  if (!response.ok) {
    throw new Error(extractError(payload) ?? `HTTP ${response.status}`);
  }

  if (payload && typeof payload === "object" && "success" in payload) {
    if (!payload.success || !payload.data) {
      throw new Error(payload.message ?? "Backend request failed");
    }
    return toCamelCaseMessages(payload.data);
  }

  return toCamelCaseMessages((payload ?? []) as ConversationMessage[]);
}

export async function closeConversation(config: WidgetConfig, conversationId: string): Promise<void> {
  const response = await fetch(`${config.backendUrl.replace(/\/$/, "")}/api/v1/conversations/${conversationId}/close`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    }
  });
  const payload = (await response.json().catch(() => null)) as BackendEnvelope<unknown> | null;
  if (!response.ok) {
    throw new Error(extractError(payload) ?? `HTTP ${response.status}`);
  }
  if (payload && typeof payload === "object" && "success" in payload && !payload.success) {
    throw new Error(payload.message ?? "Backend request failed");
  }
}

export async function fetchWidgetTenant(config: WidgetConfig): Promise<WidgetTenant> {
  const response = await fetch(`${config.backendUrl.replace(/\/$/, "")}/api/v1/tenants/${config.tenantId}`);
  const payload = (await response.json().catch(() => null)) as BackendEnvelope<WidgetTenant> | WidgetTenant | null;
  if (!response.ok) {
    throw new Error(extractError(payload) ?? `HTTP ${response.status}`);
  }

  if (payload && typeof payload === "object" && "success" in payload) {
    if (!payload.success || !payload.data) {
      throw new Error(payload.message ?? "Backend request failed");
    }
    return normalizeTenant(payload.data);
  }

  if (!payload) {
    throw new Error("Empty response from backend");
  }

  return normalizeTenant(payload as WidgetTenant);
}

export function getCustomerId(tenantId: string): string {
  const key = `aics-widget-customer-${tenantId}`;
  const stored = localStorage.getItem(key);
  if (stored) return stored;
  const created = `anonymous_${crypto.randomUUID?.() ?? Math.random().toString(36).slice(2)}`;
  localStorage.setItem(key, created);
  return created;
}

export function getConversationId(tenantId: string): string {
  const key = `aics-widget-conversation-${tenantId}`;
  const stored = localStorage.getItem(key);
  if (stored) return stored;
  const created = createExternalConversationId();
  localStorage.setItem(key, created);
  return created;
}

export function resetConversationId(tenantId: string): string {
  const created = createExternalConversationId();
  localStorage.setItem(`aics-widget-conversation-${tenantId}`, created);
  clearBackendConversationId(tenantId);
  return created;
}

export function getBackendConversationId(tenantId: string): string | null {
  return localStorage.getItem(`aics-widget-backend-conversation-${tenantId}`);
}

export function setBackendConversationId(tenantId: string, conversationId: string) {
  localStorage.setItem(`aics-widget-backend-conversation-${tenantId}`, conversationId);
}

export function clearBackendConversationId(tenantId: string) {
  localStorage.removeItem(`aics-widget-backend-conversation-${tenantId}`);
}

function createExternalConversationId() {
  return `web_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
}

function toCamelCaseMessages(messages: ConversationMessage[]): ConversationMessage[] {
  return messages.map((message) => ({
    id: message.id,
    conversationId: message.conversationId ?? (message as unknown as { conversation_id: string }).conversation_id,
    senderType: message.senderType ?? (message as unknown as { sender_type: ConversationMessage["senderType"] }).sender_type,
    rawMessageEncrypted: message.rawMessageEncrypted ?? (message as unknown as { raw_message_encrypted?: string | null }).raw_message_encrypted,
    maskedMessage: message.maskedMessage ?? (message as unknown as { masked_message: string }).masked_message,
    hasPii: message.hasPii ?? (message as unknown as { has_pii: boolean }).has_pii,
    piiDetectedCount: message.piiDetectedCount ?? (message as unknown as { pii_detected_count: number }).pii_detected_count,
    aiGenerated: message.aiGenerated ?? (message as unknown as { ai_generated: boolean }).ai_generated,
    createdAt: message.createdAt ?? (message as unknown as { created_at: string }).created_at
  }));
}

function extractError(payload: unknown): string | null {
  if (payload && typeof payload === "object" && "message" in payload) {
    const message = (payload as { message?: unknown }).message;
    return typeof message === "string" ? message : null;
  }
  return null;
}

function normalizeTenant(tenant: WidgetTenant): WidgetTenant {
  const rawStatus = String((tenant as unknown as { status?: string }).status ?? "UNKNOWN").toUpperCase();
  return {
    id: tenant.id,
    name: tenant.name,
    status: rawStatus === "ACTIVE" || rawStatus === "SUSPENDED" || rawStatus === "DELETED" ? rawStatus : "UNKNOWN"
  };
}
