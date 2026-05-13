export type WidgetPosition = "bottom-right" | "bottom-left";

export type WidgetConfig = {
  tenantId: string;
  widgetKey: string;
  backendUrl: string;
  locale: string;
  position: WidgetPosition;
  customerId?: string;
};

export type ChatRole = "customer" | "ai" | "system";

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
