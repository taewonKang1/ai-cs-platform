export type WidgetPosition = "bottom-right" | "bottom-left";

export type WidgetConfig = {
  tenantId: string;
  widgetKey: string;
  backendUrl: string;
  locale: string;
  position: WidgetPosition;
  customerId?: string;
};

export type WidgetTenantStatus = "ACTIVE" | "SUSPENDED" | "DELETED" | "UNKNOWN";

export type WidgetTenant = {
  id: string;
  name?: string;
  status: WidgetTenantStatus;
};

export type ChatRole = "customer" | "ai" | "agent" | "system";

export type ChatMessage = {
  id: string;
  role: ChatRole;
  text: string;
  createdAt: string;
  status: "sent" | "sending" | "failed";
};

export type BackendEnvelope<T> = {
  success: boolean;
  data: T | null;
  message: string | null;
};

export type ConversationMessage = {
  id: string;
  conversationId: string;
  senderType: "CUSTOMER" | "AI" | "HUMAN_AGENT" | "ADMIN";
  rawMessageEncrypted?: string | null;
  maskedMessage: string;
  hasPii: boolean;
  piiDetectedCount: number;
  aiGenerated: boolean;
  createdAt: string;
};

export type MessageIngestResponse = {
  accepted: boolean;
  traceId?: string;
  trace_id?: string;
  conversationId?: string;
  conversation_id?: string;
  status: string;
  reply?: {
    type: string;
    text: string;
  };
};
