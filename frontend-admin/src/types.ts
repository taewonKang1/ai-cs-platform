export type ApiResponse<T> = {
  success: boolean;
  data: T | null;
  message: string | null;
};

export type AdminConfig = {
  baseUrl: string;
  tenantId: string;
  apiKey: string;
  agentId: string;
  customerId: string;
};

export type Tenant = {
  id: string;
  name: string;
  businessType?: string;
  plan: string;
  status: "ACTIVE" | "SUSPENDED" | "DELETED";
  createdAt?: string;
  updatedAt?: string;
};

export type TenantSetting = {
  id?: string;
  tenantId: string;
  defaultLocale: string;
  timezone: string;
  rawRetentionDays: number;
  handoffEnabled: boolean;
  autoLearningEnabled: boolean;
};

export type TenantApiKey = {
  id: string;
  tenantId: string;
  apiKeyHash: string;
  status: "ACTIVE" | "WARNING" | "SUSPENDED" | "REVOKED";
  suspendedReason?: string | null;
  createdAt: string;
  suspendedAt?: string | null;
  revokedAt?: string | null;
};

export type ConversationStatus = "OPEN" | "AI_PROCESSING" | "HANDOFF" | "CLOSED";
export type Channel = "WEB_CHAT" | "EMAIL" | "NAVER" | "KAKAO";
export type RiskLevel = "LOW" | "MEDIUM" | "HIGH";

export type Conversation = {
  id: string;
  tenantId: string;
  channel: Channel | string;
  externalConversationId?: string | null;
  customerRef?: string | null;
  status: ConversationStatus;
  assignedAgentId?: string | null;
  createdAt: string;
  updatedAt: string;
  intent?: string;
  riskLevel?: RiskLevel;
  lastMessage?: string;
  slaMinutes?: number;
};

export type SenderType = "CUSTOMER" | "AI" | "HUMAN_AGENT" | "ADMIN";

export type ConversationMessage = {
  id: string;
  conversationId: string;
  senderType: SenderType;
  rawMessageVaultRef?: string | null;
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

export type AgentAssistResponse = {
  answer: string;
  intentName?: string;
  handlingType?: string;
  confidence?: number;
  sources?: Array<{
    documentId?: number | null;
    chunkId?: string | null;
    title?: string | null;
    score?: number | null;
  }>;
  llmProvider?: string | null;
  llmModel?: string | null;
};

export type CreditBalance = {
  tenantId: string;
  planId: string;
  includedCredits: number;
  purchasedCredits: number;
  usedCredits: number;
  remainingCredits: number;
  billingPeriodStart: string;
  billingPeriodEnd: string;
  status: "ACTIVE" | "WARNING" | "EXHAUSTED";
  updatedAt: string;
};

export type CreditLedger = {
  id: string;
  tenantId: string;
  conversationId?: string | null;
  messageId?: string | null;
  eventType: string;
  reservedCredit?: number | null;
  settledCredit?: number | null;
  status: "RESERVED" | "SETTLED" | "REFUNDED" | "FAILED";
  createdAt: string;
};

export type KnowledgeDocument = {
  id: string;
  documentId?: number;
  title: string;
  docType: string;
  visibility: "customer_public" | "internal_only";
  version: string;
  status: "DRAFT" | "APPROVED" | "INDEXING" | "READY" | "ARCHIVED";
  chunkCount: number;
  fileName?: string;
  sampleChunks?: string[];
  updatedAt: string;
};

export type FaqCandidate = {
  id: string;
  question: string;
  answer: string;
  repeatCount: number;
  sourceIntent: string;
  riskLevel: RiskLevel;
  status: "PENDING" | "APPROVED" | "REJECTED";
};

export type ApprovalRequest = {
  id: string;
  requestType: string;
  requestedByAgent: string;
  proposedAction: string;
  reason: string;
  riskLevel: RiskLevel;
  status: "PENDING" | "APPROVED" | "REJECTED";
  createdAt: string;
};

export type AuditLog = {
  id: string;
  tenantId: string;
  actorType: string;
  actorId?: string | null;
  action: string;
  resourceType?: string | null;
  resourceId?: string | null;
  reason?: string | null;
  metadata?: string | null;
  createdAt: string;
};

export type FeatureFlag = {
  name: string;
  label: string;
  description: string;
  enabled: boolean;
  required: boolean;
};
