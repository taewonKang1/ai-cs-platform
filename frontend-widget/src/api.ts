import type { BackendEnvelope, MessageIngestResponse, WidgetConfig } from "./types";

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
  const created = `web_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
  localStorage.setItem(key, created);
  return created;
}

function extractError(payload: unknown): string | null {
  if (payload && typeof payload === "object" && "message" in payload) {
    const message = (payload as { message?: unknown }).message;
    return typeof message === "string" ? message : null;
  }
  return null;
}
