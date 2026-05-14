import type {
  ApiResponse,
  AgentAssistResponse,
  Conversation,
  ConversationMessage,
  CreditBalance,
  CreditLedger,
  AuditLog,
  ApprovalRequest,
  FeatureFlag,
  KnowledgeDocument,
  MessageIngestResponse,
  Tenant,
  TenantApiKey,
  TenantSetting
} from "./types";

export class BackendApi {
  constructor(private readonly baseUrl: string) {}

  async request<T>(path: string, init?: RequestInit): Promise<T> {
    const isMultipartRequest = init?.body instanceof FormData;
    const body =
      !isMultipartRequest && typeof init?.body === "string" && isJsonRequest(init)
        ? JSON.stringify(toSnakeCaseKeys(JSON.parse(init.body)))
        : init?.body;

    const response = await fetch(`${this.baseUrl}${path}`, {
      headers: isMultipartRequest
        ? init?.headers
        : {
            "Content-Type": "application/json",
            ...(init?.headers ?? {})
          },
      ...init,
      body
    });

    const payload = (await response.json().catch(() => null)) as ApiResponse<T> | T | null;
    if (!response.ok) {
      throw new Error(extractMessage(payload) ?? `HTTP ${response.status}`);
    }

    if (isApiResponse<T>(payload)) {
      if (!payload.success) {
        throw new Error(payload.message ?? "Backend request failed");
      }
      return toCamelCaseKeys(payload.data) as T;
    }

    return toCamelCaseKeys(payload) as T;
  }

  createTenant(body: { name: string; businessType: string; plan: string }) {
    return this.request<Tenant>("/api/v1/tenants", {
      method: "POST",
      body: JSON.stringify(body)
    });
  }

  getTenants() {
    return this.request<Tenant[]>("/api/v1/tenants");
  }

  getTenant(tenantId: string) {
    return this.request<Tenant>(`/api/v1/tenants/${tenantId}`);
  }

  updateTenantStatus(tenantId: string, status: Tenant["status"]) {
    return this.request<Tenant>(`/api/v1/tenants/${tenantId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status })
    });
  }

  deleteTenant(tenantId: string) {
    return this.request<Tenant>(`/api/v1/tenants/${tenantId}`, {
      method: "DELETE"
    });
  }

  getTenantSettings(tenantId: string) {
    return this.request<TenantSetting>(`/api/v1/tenants/${tenantId}/settings`);
  }

  updateTenantSettings(tenantId: string, settings: TenantSetting) {
    return this.request<TenantSetting>(`/api/v1/tenants/${tenantId}/settings`, {
      method: "PATCH",
      body: JSON.stringify(settings)
    });
  }

  getConversations(tenantId: string) {
    return this.request<Conversation[]>(`/api/v1/conversations?tenantId=${encodeURIComponent(tenantId)}`);
  }

  getMessages(conversationId: string) {
    return this.request<ConversationMessage[]>(`/api/v1/conversations/${conversationId}/messages`);
  }

  handoff(conversationId: string, agentId: string) {
    return this.request<Conversation>(`/api/v1/conversations/${conversationId}/handoff`, {
      method: "POST",
      body: JSON.stringify({ agentId })
    });
  }

  closeConversation(conversationId: string) {
    return this.request<Conversation>(`/api/v1/conversations/${conversationId}/close`, {
      method: "POST"
    });
  }

  sendAgentMessage(conversationId: string, agentId: string, message: string) {
    return this.request<ConversationMessage>(`/api/v1/conversations/${conversationId}/messages/agent`, {
      method: "POST",
      body: JSON.stringify({ agentId, message })
    });
  }

  askAgentAssist(conversationId: string, question: string) {
    return this.request<AgentAssistResponse>(`/api/v1/conversations/${conversationId}/agent-assist/ask`, {
      method: "POST",
      body: JSON.stringify({ question })
    });
  }

  ingestMessage(body: {
    tenantId: string;
    channel: string;
    customerId: string;
    conversationId: string;
    apiKey: string;
    message: { text: string };
    customPatterns?: Array<{ entity_type: string; pattern: string }>;
    options?: Record<string, unknown>;
  }) {
    return this.request<MessageIngestResponse>("/api/v1/messages/ingest", {
      method: "POST",
      body: JSON.stringify(body)
    });
  }

  getApiKeys(tenantId: string) {
    return this.request<TenantApiKey[]>(`/api/v1/tenants/${tenantId}/api-keys`);
  }

  createApiKey(tenantId: string, rawApiKey: string) {
    return this.request<TenantApiKey>(`/api/v1/tenants/${tenantId}/api-keys`, {
      method: "POST",
      body: JSON.stringify({ rawApiKey })
    });
  }

  suspendApiKey(tenantId: string, apiKeyId: string, reason: string) {
    return this.request<TenantApiKey>(`/api/v1/tenants/${tenantId}/api-keys/${apiKeyId}/suspend`, {
      method: "PATCH",
      body: JSON.stringify({ reason })
    });
  }

  revokeApiKey(tenantId: string, apiKeyId: string) {
    return this.request<void>(`/api/v1/tenants/${tenantId}/api-keys/${apiKeyId}/revoke`, {
      method: "PATCH"
    });
  }

  getCreditBalance(tenantId: string) {
    return this.request<CreditBalance>(`/api/v1/billing/credits/${tenantId}`);
  }

  initializeCreditBalance(tenantId: string, planId: string, includedCredits: number) {
    return this.request<CreditBalance>(`/api/v1/billing/credits/${tenantId}/initialize`, {
      method: "POST",
      body: JSON.stringify({ planId, includedCredits })
    });
  }

  getCreditLedger(tenantId: string) {
    return this.request<CreditLedger[]>(`/api/v1/billing/ledger/${tenantId}`);
  }

  getApprovals(tenantId: string) {
    return this.request<ApprovalRequest[]>(`/api/v1/approvals?tenantId=${encodeURIComponent(tenantId)}`);
  }

  createApproval(body: {
    tenantId: string;
    requestType: string;
    proposedAction: string;
    reason: string;
    riskLevel: string;
    requestedByAgent: string;
  }) {
    return this.request<ApprovalRequest>("/api/v1/approvals", {
      method: "POST",
      body: JSON.stringify(body)
    });
  }

  approveApproval(approvalId: string, approverId: string) {
    return this.request<ApprovalRequest>(`/api/v1/approvals/${approvalId}/approve`, {
      method: "POST",
      body: JSON.stringify({ approverId })
    });
  }

  rejectApproval(approvalId: string, approverId: string) {
    return this.request<ApprovalRequest>(`/api/v1/approvals/${approvalId}/reject`, {
      method: "POST",
      body: JSON.stringify({ approverId })
    });
  }

  getFeatures(tenantId: string) {
    return this.request<Array<Pick<FeatureFlag, "name" | "label" | "required" | "enabled">>>(
      `/api/v1/tenants/${tenantId}/features`
    );
  }

  updateFeature(tenantId: string, featureName: string, enabled: boolean) {
    return this.request<Pick<FeatureFlag, "name" | "label" | "required" | "enabled">>(
      `/api/v1/tenants/${tenantId}/features/${featureName}`,
      {
        method: "PATCH",
        body: JSON.stringify({ enabled })
      }
    );
  }

  uploadAndIndexKnowledgeDocument(body: { title: string; docType: string; file: File }) {
    const form = new FormData();
    form.append("title", body.title);
    form.append("docType", body.docType);
    form.append("file", body.file);

    return this.request<{
      documentId: number;
      title: string;
      docType: string;
      fileName: string;
      filePath: string;
      status: KnowledgeDocument["status"];
      chunkCount: number;
      sampleChunks: string[];
    }>("/api/v1/knowledge/documents/index", {
      method: "POST",
      body: form
    });
  }

  getAuditLogs(tenantId: string) {
    return this.request<AuditLog[]>(`/api/v1/audit?tenantId=${encodeURIComponent(tenantId)}`);
  }

  logPiiAccess(body: { tenantId: string; userId: string; messageId: string; reason: string }) {
    return this.request<AuditLog>("/api/v1/audit/pii-access", {
      method: "POST",
      body: JSON.stringify(body)
    });
  }

  testAiIndex() {
    return this.request<unknown>("/test/ai/index");
  }

  testAiAsk() {
    return this.request<unknown>("/test/ai/ask");
  }
}

function isApiResponse<T>(payload: ApiResponse<T> | T | null): payload is ApiResponse<T> {
  return Boolean(payload && typeof payload === "object" && "success" in payload && "data" in payload);
}

function extractMessage(payload: unknown): string | null {
  if (payload && typeof payload === "object" && "message" in payload) {
    const message = (payload as { message?: unknown }).message;
    return typeof message === "string" ? message : null;
  }
  return null;
}

function isJsonRequest(init?: RequestInit) {
  const headers = init?.headers;
  if (!headers) return true;
  if (headers instanceof Headers) {
    return headers.get("Content-Type")?.includes("application/json") ?? true;
  }
  if (Array.isArray(headers)) {
    return headers.some(([key, value]) => key.toLowerCase() === "content-type" && value.includes("application/json"));
  }
  return String((headers as Record<string, string>)["Content-Type"] ?? (headers as Record<string, string>)["content-type"] ?? "application/json").includes(
    "application/json"
  );
}

function toCamelCaseKeys(value: unknown): unknown {
  if (Array.isArray(value)) {
    return value.map(toCamelCaseKeys);
  }
  if (value && typeof value === "object" && value.constructor === Object) {
    return Object.fromEntries(
      Object.entries(value as Record<string, unknown>).map(([key, innerValue]) => [snakeToCamel(key), toCamelCaseKeys(innerValue)])
    );
  }
  return value;
}

function toSnakeCaseKeys(value: unknown): unknown {
  if (Array.isArray(value)) {
    return value.map(toSnakeCaseKeys);
  }
  if (value && typeof value === "object" && value.constructor === Object) {
    return Object.fromEntries(
      Object.entries(value as Record<string, unknown>).map(([key, innerValue]) => [camelToSnake(key), toSnakeCaseKeys(innerValue)])
    );
  }
  return value;
}

function snakeToCamel(value: string) {
  return value.replace(/_([a-z])/g, (_, character: string) => character.toUpperCase());
}

function camelToSnake(value: string) {
  return value.replace(/[A-Z]/g, (character) => `_${character.toLowerCase()}`);
}
