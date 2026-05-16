import {
  Activity,
  AlertTriangle,
  Bot,
  BookOpen,
  Check,
  ClipboardCheck,
  Copy,
  CreditCard,
  FileText,
  Gauge,
  Inbox,
  KeyRound,
  LayoutDashboard,
  Lock,
  MessageSquare,
  Moon,
  PlugZap,
  Radio,
  RefreshCcw,
  Search,
  Send,
  ShieldCheck,
  Sun,
  Upload,
  UserRound,
  type LucideIcon
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { BackendApi } from "./api";
import {
  defaultFeatureFlags,
  mockApiKeys,
  mockApprovals,
  mockConversations,
  mockCreditBalance,
  mockFaqCandidates,
  mockKnowledgeDocuments,
  mockMessages
} from "./mockData";
import type {
  AdminConfig,
  AgentAssistResponse,
  AuditLog,
  ApprovalRequest,
  Conversation,
  ConversationMessage,
  ConversationStatus,
  CreditBalance,
  CreditLedger,
  FaqCandidate,
  FeatureFlag,
  KnowledgeDocument,
  RiskLevel,
  Tenant,
  TenantApiKey,
  TenantSetting
} from "./types";

type Page =
  | "dashboard"
  | "tenant"
  | "conversations"
  | "knowledge"
  | "faq"
  | "approvals"
  | "billing"
  | "keys"
  | "agent"
  | "pii"
  | "lab";

type ApiState = {
  loading: boolean;
  mode: "mock" | "live";
  message: string;
  lastSync: string;
};

type ThemeMode = "light" | "dark";

const navItems: Array<{ id: Page; label: string; icon: LucideIcon }> = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "tenant", label: "Tenant Setup", icon: ShieldCheck },
  { id: "conversations", label: "Conversations", icon: Inbox },
  { id: "knowledge", label: "Knowledge", icon: BookOpen },
  { id: "faq", label: "FAQ Candidates", icon: ClipboardCheck },
  { id: "approvals", label: "Approvals", icon: Check },
  { id: "billing", label: "Billing", icon: CreditCard },
  { id: "keys", label: "API Keys", icon: KeyRound },
  { id: "agent", label: "Agent Settings", icon: Bot },
  { id: "pii", label: "PII Policy", icon: ShieldCheck },
  { id: "lab", label: "API Lab", icon: PlugZap }
];

const defaultConfig: AdminConfig = {
  baseUrl: import.meta.env.VITE_BACKEND_API_URL ?? "http://localhost:8080",
  tenantId: import.meta.env.VITE_DEFAULT_TENANT_ID ?? "f10fd2fd-7156-450d-bd1a-6193f7c658ac",
  apiKey: "dev-widget-key-final",
  agentId: "agent-yoon",
  customerId: "anonymous_dev"
};

const defaultTenantSettings: TenantSetting = {
  tenantId: "",
  defaultLocale: "ko-KR",
  timezone: "Asia/Seoul",
  rawRetentionDays: 30,
  handoffEnabled: true,
  autoLearningEnabled: false
};

const channels = [
  { name: "Web Chat", status: "ACTIVE", key: "WEB_CHAT", note: "widget-loader.js ready" },
  { name: "Email", status: "PLANNED", key: "EMAIL", note: "adapter pending" },
  { name: "Naver TalkTalk", status: "PLANNED", key: "NAVER", note: "webhook pending" },
  { name: "Kakao Consulttalk", status: "PLANNED", key: "KAKAO", note: "sandbox pending" }
];

export default function App() {
  const [page, setPage] = useState<Page>("dashboard");
  const [config, setConfig] = useState<AdminConfig>(() => loadConfig());
  const [themeMode, setThemeMode] = useState<ThemeMode>(() => getInitialThemeMode("aics-admin-theme"));
  const api = useMemo(() => new BackendApi(config.baseUrl.replace(/\/$/, "")), [config.baseUrl]);

  const [apiState, setApiState] = useState<ApiState>({
    loading: false,
    mode: "mock",
    message: "Mock data ready. Run backend and refresh to use live APIs.",
    lastSync: "-"
  });
  const [tenant, setTenant] = useState<Tenant | null>(null);
  const [tenantList, setTenantList] = useState<Tenant[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>(mockConversations);
  const [messagesByConversation, setMessagesByConversation] = useState<Record<string, ConversationMessage[]>>(mockMessages);
  const [selectedConversationId, setSelectedConversationId] = useState(mockConversations[0]?.id ?? "");
  const [creditBalance, setCreditBalance] = useState<CreditBalance>(mockCreditBalance);
  const [creditLedger, setCreditLedger] = useState<CreditLedger[]>([]);
  const [apiKeys, setApiKeys] = useState<TenantApiKey[]>(mockApiKeys);
  const [documents, setDocuments] = useState<KnowledgeDocument[]>(mockKnowledgeDocuments);
  const [faqCandidates, setFaqCandidates] = useState<FaqCandidate[]>(mockFaqCandidates);
  const [approvals, setApprovals] = useState<ApprovalRequest[]>(mockApprovals);
  const [features, setFeatures] = useState<FeatureFlag[]>(defaultFeatureFlags);
  const [tenantSettings, setTenantSettings] = useState<TenantSetting>(defaultTenantSettings);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [toast, setToast] = useState("");
  const [tenantForm, setTenantForm] = useState({ name: "North Market", businessType: "ECOMMERCE", plan: "STARTER" });
  const [creditInitForm, setCreditInitForm] = useState({ planId: "STARTER", includedCredits: 10000 });

  const [conversationFilter, setConversationFilter] = useState({
    status: "ALL",
    channel: "ALL",
    risk: "ALL",
    query: ""
  });
  const [ingestText, setIngestText] = useState("주문번호 20260509-1234 환불 가능한가요?");
  const [agentReplyText, setAgentReplyText] = useState("확인했습니다. 요청하신 내용은 상담원이 이어서 안내드리겠습니다.");
  const [assistQuestion, setAssistQuestion] = useState("이 고객에게 어떤 정책을 확인해서 안내하면 좋을까?");
  const [assistResult, setAssistResult] = useState<AgentAssistResponse | null>(null);
  const [assistLoading, setAssistLoading] = useState(false);
  const [revealedRawMessageIds, setRevealedRawMessageIds] = useState<Set<string>>(() => new Set());
  const [labResult, setLabResult] = useState("");
  const [newApiKey, setNewApiKey] = useState("dev-widget-key-final");
  const [rawReason, setRawReason] = useState("");
  const [patternState, setPatternState] = useState({
    entityType: "ORDER_ID",
    pattern: "[0-9]{8}-[0-9]{4}",
    testText: "주문번호 20260509-1234 환불 가능한가요?"
  });

  const selectedConversation = conversations.find((conversation) => conversation.id === selectedConversationId) ?? conversations[0];
  const selectedMessages = selectedConversation ? messagesByConversation[selectedConversation.id] ?? [] : [];

  const loadMessagesForConversations = useCallback(
    async (conversationsToLoad: Conversation[]) => {
      const results = await Promise.allSettled(
        conversationsToLoad.map(async (conversation) => {
          const messages = await api.getMessages(conversation.id);
          return [conversation.id, messages] as const;
        })
      );
      const loadedMessages = Object.fromEntries(
        results.flatMap((result) => (result.status === "fulfilled" ? [result.value] : []))
      ) as Record<string, ConversationMessage[]>;

      if (Object.keys(loadedMessages).length > 0) {
        setMessagesByConversation((current) => ({ ...current, ...loadedMessages }));
      }

      return loadedMessages;
    },
    [api]
  );

  const refreshBackend = useCallback(async () => {
    if (!isUuid(config.tenantId)) {
      setApiState((state) => ({ ...state, loading: true, message: "Loading tenant list..." }));
      try {
        const liveTenants = await api.getTenants();
        setTenantList(sortTenants(liveTenants));
        setApiState({
          loading: false,
          mode: "live",
          message: "Tenant 목록을 불러왔습니다. 사용할 tenant id를 선택하세요.",
          lastSync: new Date().toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit" })
        });
      } catch (error) {
        setApiState({
          loading: false,
          mode: "mock",
          message:
            error instanceof Error
              ? `Tenant 목록 조회 실패: ${error.message}`
              : "Create or paste a UUID tenant first. Backend tenant APIs require a UUID value.",
          lastSync: new Date().toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit" })
        });
      }
      return;
    }

    setApiState((state) => ({ ...state, loading: true, message: "Refreshing backend data..." }));
    const [
      tenantListResult,
      tenantResult,
      conversationResult,
      apiKeyResult,
      creditResult,
      settingsResult,
      featureResult,
      approvalResult,
      ledgerResult,
      auditResult
    ] = await Promise.allSettled([
      api.getTenants(),
      api.getTenant(config.tenantId),
      api.getConversations(config.tenantId),
      api.getApiKeys(config.tenantId),
      api.getCreditBalance(config.tenantId),
      api.getTenantSettings(config.tenantId),
      api.getFeatures(config.tenantId),
      api.getApprovals(config.tenantId),
      api.getCreditLedger(config.tenantId),
      api.getAuditLogs(config.tenantId)
    ]);

    let successCount = 0;
    if (tenantListResult.status === "fulfilled") {
      successCount += 1;
      setTenantList(sortTenants(tenantListResult.value));
    }
    if (tenantResult.status === "fulfilled") {
      successCount += 1;
      setTenant(tenantResult.value);
    }
    if (conversationResult.status === "fulfilled") {
      successCount += 1;
      const liveConversations = enrichConversations(conversationResult.value);
      setConversations(liveConversations);
      setSelectedConversationId((current) =>
        liveConversations.some((conversation) => conversation.id === current) ? current : liveConversations[0]?.id || ""
      );
      if (liveConversations.length > 0) {
        await loadMessagesForConversations(liveConversations);
      } else {
        setMessagesByConversation({});
      }
    }
    if (apiKeyResult.status === "fulfilled") {
      successCount += 1;
      setApiKeys(apiKeyResult.value);
    }
    if (creditResult.status === "fulfilled") {
      successCount += 1;
      setCreditBalance(coerceCreditBalance(creditResult.value));
    }
    if (settingsResult.status === "fulfilled") {
      successCount += 1;
      setTenantSettings(settingsResult.value);
    }
    if (featureResult.status === "fulfilled") {
      successCount += 1;
      setFeatures(mergeFeatureDescriptions(featureResult.value));
    }
    if (approvalResult.status === "fulfilled") {
      successCount += 1;
      setApprovals(approvalResult.value);
    }
    if (ledgerResult.status === "fulfilled") {
      successCount += 1;
      setCreditLedger(ledgerResult.value.map(coerceCreditLedger));
    }
    if (auditResult.status === "fulfilled") {
      successCount += 1;
      setAuditLogs(auditResult.value);
    }

    const failed = [
      tenantListResult,
      tenantResult,
      conversationResult,
      apiKeyResult,
      creditResult,
      settingsResult,
      featureResult,
      approvalResult,
      ledgerResult,
      auditResult
    ].filter((result) => result.status === "rejected");
    setApiState({
      loading: false,
      mode: successCount > 0 ? "live" : "mock",
      message:
        successCount > 0
          ? `${successCount} backend endpoint(s) responded. ${failed.length ? `${failed.length} area(s) remain in mock mode.` : "All connected areas refreshed."}`
          : failed[0]?.status === "rejected"
            ? failed[0].reason instanceof Error
              ? failed[0].reason.message
              : "Backend unavailable. Mock data is active."
            : "Backend unavailable. Mock data is active.",
      lastSync: new Date().toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit" })
    });
  }, [api, config.tenantId, loadMessagesForConversations]);

  const refreshInbox = useCallback(async () => {
    if (!isUuid(config.tenantId)) {
      return;
    }

    const liveConversations = enrichConversations(await api.getConversations(config.tenantId));
    setConversations(liveConversations);

    const nextSelectedId = liveConversations.some((conversation) => conversation.id === selectedConversationId)
      ? selectedConversationId
      : liveConversations[0]?.id ?? "";

    if (nextSelectedId && nextSelectedId !== selectedConversationId) {
      setSelectedConversationId(nextSelectedId);
    }

    if (nextSelectedId) {
      const messages = await api.getMessages(nextSelectedId);
      setMessagesByConversation((current) => ({ ...current, [nextSelectedId]: messages }));
    }
  }, [api, config.tenantId, selectedConversationId]);

  const refreshBilling = useCallback(async () => {
    if (!isUuid(config.tenantId)) {
      return;
    }

    const [creditResult, ledgerResult] = await Promise.allSettled([
      api.getCreditBalance(config.tenantId),
      api.getCreditLedger(config.tenantId)
    ]);

    if (creditResult.status === "fulfilled") {
      setCreditBalance(coerceCreditBalance(creditResult.value));
    }
    if (ledgerResult.status === "fulfilled") {
      setCreditLedger(ledgerResult.value.map(coerceCreditLedger));
    }
  }, [api, config.tenantId]);

  useEffect(() => {
    localStorage.setItem("aics-admin-config", JSON.stringify(config));
  }, [config]);

  useEffect(() => {
    document.documentElement.dataset.theme = themeMode;
    localStorage.setItem("aics-admin-theme", themeMode);
  }, [themeMode]);

  useEffect(() => {
    void refreshBackend();
  }, [refreshBackend]);

  useEffect(() => {
    if (selectedConversationId) {
      void loadMessages(selectedConversationId);
    }
  }, [selectedConversationId]);

  useEffect(() => {
    if (page !== "conversations" || !isUuid(config.tenantId)) {
      return undefined;
    }

    void refreshInbox();
    const intervalId = window.setInterval(() => void refreshInbox(), 3000);
    return () => window.clearInterval(intervalId);
  }, [page, config.tenantId, refreshInbox]);

  useEffect(() => {
    if ((page !== "billing" && page !== "dashboard") || !isUuid(config.tenantId)) {
      return undefined;
    }

    void refreshBilling();
    const intervalId = window.setInterval(() => void refreshBilling(), 3000);
    return () => window.clearInterval(intervalId);
  }, [page, config.tenantId, refreshBilling]);

  async function loadMessages(conversationId: string) {
    if (!isUuid(conversationId)) {
      setMessagesByConversation((current) => ({ ...current, [conversationId]: current[conversationId] ?? mockMessages[conversationId] ?? [] }));
      return;
    }

    try {
      const messages = await api.getMessages(conversationId);
      setMessagesByConversation((current) => ({ ...current, [conversationId]: messages }));
    } catch {
      setMessagesByConversation((current) => ({ ...current, [conversationId]: current[conversationId] ?? mockMessages[conversationId] ?? [] }));
    }
  }

  async function handleHandoff(conversationId: string) {
    if (!isUuid(conversationId)) {
      localConversationStatus(conversationId, "HANDOFF", config.agentId);
      notify("Mock handoff applied.");
      return;
    }

    try {
      const updated = await api.handoff(conversationId, config.agentId);
      updateConversation(updated);
      notify("상담원 전환 요청을 backend에 반영했습니다.");
    } catch (error) {
      localConversationStatus(conversationId, "HANDOFF", config.agentId);
      notify(error instanceof Error ? `Mock handoff applied: ${error.message}` : "Mock handoff applied.");
    }
  }

  async function handleClose(conversationId: string) {
    if (!isUuid(conversationId)) {
      localConversationStatus(conversationId, "CLOSED");
      notify("Mock close applied.");
      return;
    }

    try {
      const updated = await api.closeConversation(conversationId);
      updateConversation(updated);
      notify("상담을 종료했습니다.");
    } catch (error) {
      localConversationStatus(conversationId, "CLOSED");
      notify(error instanceof Error ? `Mock close applied: ${error.message}` : "Mock close applied.");
    }
  }

  async function handleIngest() {
    if (!config.apiKey.trim()) {
      setLabResult("apiKey is required for /api/v1/messages/ingest.");
      return;
    }

    const conversationId = selectedConversation?.externalConversationId || selectedConversation?.id || `conv_${Date.now()}`;
    const requestBody = {
      tenantId: config.tenantId,
      channel: "WEB_CHAT",
      customerId: config.customerId,
      conversationId,
      apiKey: config.apiKey,
      message: { text: ingestText },
      customPatterns: [{ entity_type: patternState.entityType, pattern: patternState.pattern }],
      options: {
        mask_name: true,
        mask_phone: true,
        mask_email: true,
        mask_order_id: true,
        mask_delivery_secret: true
      }
    };

    setLabResult("Sending message ingest request...");
    try {
      const result = await api.ingestMessage(requestBody);
      const resolvedConversationId = result.conversationId ?? result.conversation_id ?? conversationId;
      setLabResult(JSON.stringify(result, null, 2));
      await refreshBackend();
      if (isUuid(resolvedConversationId)) {
        setSelectedConversationId(resolvedConversationId);
        await loadMessages(resolvedConversationId);
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : "Message ingest failed.";
      setLabResult(
        message === "Invalid API Key"
          ? "Invalid API Key. Use dev-widget-key-final for the current local test tenant, or create a new active key in API Keys and paste the raw value here."
          : message
      );
    }
  }

  async function handleAgentReply() {
    const trimmed = agentReplyText.trim();
    if (!selectedConversation || !trimmed) {
      return;
    }

    if (!isUuid(selectedConversation.id)) {
      notify("Mock 상담은 backend 답변 저장을 호출하지 않습니다. UUID 상담을 선택하거나 widget에서 실제 상담을 생성하세요.");
      return;
    }

    try {
      if (selectedConversation.status !== "HANDOFF") {
        const updated = await api.handoff(selectedConversation.id, config.agentId);
        updateConversation(updated);
      }

      const saved = await api.sendAgentMessage(selectedConversation.id, config.agentId, trimmed);
      setMessagesByConversation((current) => ({
        ...current,
        [selectedConversation.id]: [...(current[selectedConversation.id] ?? []), saved]
      }));
      setAgentReplyText("");
      await refreshInbox();
      notify("상담원 답변을 고객 대화에 저장했습니다.");
    } catch (error) {
      notify(error instanceof Error ? `상담원 답변 저장 실패: ${error.message}` : "상담원 답변 저장 실패");
    }
  }

  async function handleAgentAssistAsk() {
    if (!selectedConversation || !assistQuestion.trim()) {
      return;
    }

    if (!isUuid(selectedConversation.id)) {
      setAssistResult({
        answer: "Mock 상담에는 backend LLM 질의를 호출하지 않습니다. UUID 상담을 선택한 뒤 다시 시도하세요.",
        handlingType: "MOCK"
      });
      return;
    }

    setAssistLoading(true);
    setAssistResult(null);
    try {
      const result = await api.askAgentAssist(selectedConversation.id, assistQuestion);
      setAssistResult(result);
    } catch (error) {
      setAssistResult({
        answer: error instanceof Error ? `LLM 질의 실패: ${error.message}` : "LLM 질의 실패",
        handlingType: "ERROR"
      });
    } finally {
      setAssistLoading(false);
    }
  }

  async function handleCreateApiKey() {
    try {
      const created = await api.createApiKey(config.tenantId, newApiKey);
      setApiKeys((current) => [created, ...current]);
      notify("API Key를 backend에 생성했습니다.");
    } catch (error) {
      setApiKeys((current) => [
        {
          id: `local_key_${Date.now()}`,
          tenantId: config.tenantId,
          apiKeyHash: `sha256:${newApiKey.slice(0, 3)}...${newApiKey.slice(-3)}`,
          status: "ACTIVE",
          createdAt: new Date().toISOString()
        },
        ...current
      ]);
      notify(error instanceof Error ? `Mock key created: ${error.message}` : "Mock key created.");
    }
  }

  async function handleSuspendApiKey(apiKeyId: string) {
    try {
      const updated = await api.suspendApiKey(config.tenantId, apiKeyId, "MANUAL");
      setApiKeys((current) => current.map((key) => (key.id === apiKeyId ? updated : key)));
    } catch {
      setApiKeys((current) => current.map((key) => (key.id === apiKeyId ? { ...key, status: "SUSPENDED", suspendedReason: "MANUAL" } : key)));
    }
  }

  async function handleRevokeApiKey(apiKeyId: string) {
    try {
      await api.revokeApiKey(config.tenantId, apiKeyId);
      setApiKeys((current) => current.map((key) => (key.id === apiKeyId ? { ...key, status: "REVOKED" } : key)));
    } catch {
      setApiKeys((current) => current.map((key) => (key.id === apiKeyId ? { ...key, status: "REVOKED" } : key)));
    }
  }

  function updateConversation(updated: Conversation) {
    setConversations((current) => current.map((conversation) => (conversation.id === updated.id ? enrichConversation(updated) : conversation)));
  }

  function localConversationStatus(conversationId: string, status: ConversationStatus, assignedAgentId?: string) {
    setConversations((current) =>
      current.map((conversation) =>
        conversation.id === conversationId
          ? { ...conversation, status, assignedAgentId: assignedAgentId ?? conversation.assignedAgentId, updatedAt: new Date().toISOString() }
          : conversation
      )
    );
  }

  function notify(message: string) {
    setToast(message);
    window.setTimeout(() => setToast(""), 3000);
  }

  function updateConfig<K extends keyof AdminConfig>(key: K, value: AdminConfig[K]) {
    setConfig((current) => ({ ...current, [key]: value }));
  }

  async function handleCreateTenant() {
    try {
      const created = await api.createTenant(tenantForm);
      setTenant(created);
      setTenantList((current) => sortTenants([created, ...current.filter((item) => item.id !== created.id)]));
      setConfig((current) => ({ ...current, tenantId: created.id }));
      setTenantSettings((current) => ({ ...current, tenantId: created.id }));
      notify("Tenant를 생성하고 현재 workspace로 선택했습니다.");
    } catch (error) {
      notify(error instanceof Error ? error.message : "Tenant 생성에 실패했습니다.");
    }
  }

  async function handleTenantStatus(status: Tenant["status"]) {
    if (!isUuid(config.tenantId)) {
      notify("UUID tenant를 먼저 선택하세요.");
      return;
    }
    try {
      const updated = await api.updateTenantStatus(config.tenantId, status);
      setTenant(updated);
      setTenantList((current) => sortTenants(current.map((item) => (item.id === updated.id ? updated : item))));
      notify(`Tenant 상태를 ${status}로 변경했습니다.`);
    } catch (error) {
      notify(error instanceof Error ? error.message : "Tenant 상태 변경에 실패했습니다.");
    }
  }

  async function handleDeleteTenant() {
    if (!isUuid(config.tenantId)) {
      notify("UUID tenant를 먼저 선택하세요.");
      return;
    }
    if (!window.confirm("현재 tenant를 삭제 상태로 전환할까요? 기존 상담/과금 데이터는 보존됩니다.")) {
      return;
    }

    try {
      const deleted = await api.deleteTenant(config.tenantId);
      setTenant(deleted);
      setTenantList((current) => sortTenants(current.map((item) => (item.id === deleted.id ? deleted : item))));
      notify("Tenant를 DELETED 상태로 변경했습니다.");
    } catch (error) {
      notify(error instanceof Error ? error.message : "Tenant 삭제에 실패했습니다.");
    }
  }

  async function handleSaveTenantSettings() {
    if (!isUuid(config.tenantId)) {
      notify("UUID tenant를 먼저 선택하세요.");
      return;
    }
    try {
      const updated = await api.updateTenantSettings(config.tenantId, { ...tenantSettings, tenantId: config.tenantId });
      setTenantSettings(updated);
      notify("Tenant settings를 backend에 저장했습니다.");
    } catch (error) {
      notify(error instanceof Error ? error.message : "Tenant settings 저장에 실패했습니다.");
    }
  }

  async function handleInitializeCredit() {
    if (!isUuid(config.tenantId)) {
      notify("UUID tenant를 먼저 선택하세요.");
      return;
    }
    try {
      const balance = await api.initializeCreditBalance(config.tenantId, creditInitForm.planId, creditInitForm.includedCredits);
      setCreditBalance(coerceCreditBalance(balance));
      notify("Credit balance를 초기화했습니다.");
    } catch (error) {
      notify(error instanceof Error ? error.message : "Credit balance 초기화에 실패했습니다.");
    }
  }

  async function handleToggleFeature(featureName: string, enabled: boolean) {
    if (!isUuid(config.tenantId)) {
      notify("UUID tenant를 먼저 선택하세요.");
      return;
    }
    try {
      const updated = await api.updateFeature(config.tenantId, featureName, enabled);
      setFeatures((current) =>
        current.map((feature) =>
          feature.name === featureName
            ? {
                ...feature,
                enabled: updated.enabled,
                required: updated.required
              }
            : feature
        )
      );
    } catch (error) {
      notify(error instanceof Error ? error.message : "Feature 업데이트에 실패했습니다.");
    }
  }

  async function handleCreateApproval() {
    if (!isUuid(config.tenantId)) {
      notify("UUID tenant를 먼저 선택하세요.");
      return;
    }
    try {
      const created = await api.createApproval({
        tenantId: config.tenantId,
        requestType: "FAQ_PUBLISH",
        proposedAction: "배송 지연 FAQ 후보를 customer_public 문서로 반영",
        reason: "Frontend approval gate live test",
        riskLevel: "MEDIUM",
        requestedByAgent: "ADMIN_CONSOLE"
      });
      setApprovals((current) => [created, ...current]);
      notify("Approval request를 생성했습니다.");
    } catch (error) {
      notify(error instanceof Error ? error.message : "Approval 생성에 실패했습니다.");
    }
  }

  async function handleResolveApproval(approvalId: string, status: ApprovalRequest["status"]) {
    try {
      const updated =
        status === "APPROVED"
          ? await api.approveApproval(approvalId, config.agentId)
          : await api.rejectApproval(approvalId, config.agentId);
      setApprovals((current) => current.map((approval) => (approval.id === approvalId ? updated : approval)));
    } catch (error) {
      setApprovals((current) => current.map((approval) => (approval.id === approvalId ? { ...approval, status } : approval)));
      notify(error instanceof Error ? `Local fallback: ${error.message}` : "Local fallback applied.");
    }
  }

  async function handlePiiAccessAudit(messageId: string, reason: string) {
    if (!isUuid(config.tenantId)) {
      notify("UUID tenant를 먼저 선택하세요.");
      return;
    }
    if (reason.trim().length < 8) {
      notify("원본 조회 사유를 8자 이상 입력하세요.");
      return;
    }
    try {
      const log = await api.logPiiAccess({ tenantId: config.tenantId, userId: config.agentId, messageId, reason });
      setAuditLogs((current) => [log, ...current]);
      setRevealedRawMessageIds((current) => new Set([...current, messageId]));
      notify("PII access audit log를 저장하고 원본을 표시합니다.");
    } catch (error) {
      notify(error instanceof Error ? error.message : "Audit log 저장에 실패했습니다.");
    }
  }

  function renderPage() {
    switch (page) {
      case "dashboard":
        return (
          <DashboardPage
            conversations={conversations}
            messagesByConversation={messagesByConversation}
            creditBalance={creditBalance}
            documents={documents}
            approvals={approvals}
          />
        );
      case "tenant":
        return (
          <TenantPage
            tenant={tenant}
            tenants={tenantList}
            config={config}
            tenantForm={tenantForm}
            setTenantForm={setTenantForm}
            tenantSettings={tenantSettings}
            setTenantSettings={setTenantSettings}
            onCreateTenant={handleCreateTenant}
            onTenantStatus={handleTenantStatus}
            onDeleteTenant={handleDeleteTenant}
            onSaveSettings={handleSaveTenantSettings}
            updateConfig={updateConfig}
          />
        );
      case "conversations":
        return (
          <ConversationsPage
            conversations={conversations}
            filter={conversationFilter}
            setFilter={setConversationFilter}
            selectedConversation={selectedConversation}
            selectedMessages={selectedMessages}
            onSelect={setSelectedConversationId}
            onHandoff={handleHandoff}
            onClose={handleClose}
            rawReason={rawReason}
            setRawReason={setRawReason}
            ingestText={ingestText}
            setIngestText={setIngestText}
            onIngest={handleIngest}
            agentReplyText={agentReplyText}
            setAgentReplyText={setAgentReplyText}
            onAgentReply={handleAgentReply}
            assistQuestion={assistQuestion}
            setAssistQuestion={setAssistQuestion}
            assistResult={assistResult}
            assistLoading={assistLoading}
            onAgentAssistAsk={handleAgentAssistAsk}
            revealedRawMessageIds={revealedRawMessageIds}
            labResult={labResult}
            onPiiAccessAudit={handlePiiAccessAudit}
          />
        );
      case "knowledge":
        return <KnowledgePage api={api} documents={documents} setDocuments={setDocuments} />;
      case "faq":
        return <FaqCandidatePage candidates={faqCandidates} setCandidates={setFaqCandidates} />;
      case "approvals":
        return <ApprovalPage approvals={approvals} onCreateApproval={handleCreateApproval} onResolveApproval={handleResolveApproval} />;
      case "billing":
        return (
          <BillingPage
            creditBalance={creditBalance}
            creditLedger={creditLedger}
            creditInitForm={creditInitForm}
            setCreditInitForm={setCreditInitForm}
            onInitializeCredit={handleInitializeCredit}
          />
        );
      case "keys":
        return (
          <KeysPage
            config={config}
            apiKeys={apiKeys}
            newApiKey={newApiKey}
            setNewApiKey={setNewApiKey}
            onCreateApiKey={handleCreateApiKey}
            onSuspendApiKey={handleSuspendApiKey}
            onRevokeApiKey={handleRevokeApiKey}
            notify={notify}
          />
        );
      case "agent":
        return <AgentSettingsPage features={features} onToggleFeature={handleToggleFeature} />;
      case "pii":
        return (
          <PiiPolicyPage
            settings={tenantSettings}
            setSettings={setTenantSettings}
            patternState={patternState}
            setPatternState={setPatternState}
            auditLogs={auditLogs}
            onSaveSettings={handleSaveTenantSettings}
          />
        );
      case "lab":
        return (
          <ApiLabPage
            api={api}
            config={config}
            ingestText={ingestText}
            setIngestText={setIngestText}
            onIngest={handleIngest}
            labResult={labResult}
          />
        );
    }
  }

  return (
    <div className="admin-shell">
      <aside className="sidebar">
        <div className="brand-block">
          <div className="brand-mark">AI</div>
          <div>
            <strong>AI CS Platform</strong>
            <span>Control console</span>
          </div>
        </div>
        <nav className="nav-list" aria-label="Admin sections">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <button key={item.id} className={cx("nav-item", page === item.id && "active")} onClick={() => setPage(item.id)}>
                <Icon size={18} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
        <div className="sidebar-footer">
          <StatusDot status={apiState.mode === "live" ? "ACTIVE" : "PLANNED"} />
          <span>{apiState.mode === "live" ? "Live backend" : "Mock fallback"}</span>
        </div>
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <div>
            <p className="eyebrow">Tenant workspace</p>
            <h1>{pageTitle(page)}</h1>
          </div>
          <div className="topbar-actions">
            <label className="config-field wide">
              <span>Backend URL</span>
              <input value={config.baseUrl} onChange={(event) => updateConfig("baseUrl", event.target.value)} />
            </label>
            <label className="config-field">
              <span>Tenant</span>
              <input value={config.tenantId} onChange={(event) => updateConfig("tenantId", event.target.value)} />
            </label>
            <label className="config-field">
              <span>Widget Key</span>
              <input type="password" value={config.apiKey} onChange={(event) => updateConfig("apiKey", event.target.value)} />
            </label>
            <label className="config-field">
              <span>Agent</span>
              <input value={config.agentId} onChange={(event) => updateConfig("agentId", event.target.value)} />
            </label>
            <button className="icon-button" onClick={() => void refreshBackend()} disabled={apiState.loading} title="Refresh backend data">
              <RefreshCcw size={18} />
            </button>
            <ThemeToggleButton themeMode={themeMode} onToggle={() => setThemeMode((mode) => (mode === "dark" ? "light" : "dark"))} />
          </div>
        </header>

        <section className={cx("api-banner", apiState.mode)}>
          <div>
            <strong>{apiState.mode === "live" ? "Backend connected" : "Development mock mode"}</strong>
            <span>{apiState.message}</span>
          </div>
          <span>Last sync: {apiState.lastSync}</span>
        </section>

        {renderPage()}
      </main>

      {toast ? <div className="toast">{toast}</div> : null}
    </div>
  );
}

function TenantPage({
  tenant,
  tenants,
  config,
  tenantForm,
  setTenantForm,
  tenantSettings,
  setTenantSettings,
  onCreateTenant,
  onTenantStatus,
  onDeleteTenant,
  onSaveSettings,
  updateConfig
}: {
  tenant: Tenant | null;
  tenants: Tenant[];
  config: AdminConfig;
  tenantForm: { name: string; businessType: string; plan: string };
  setTenantForm: React.Dispatch<React.SetStateAction<{ name: string; businessType: string; plan: string }>>;
  tenantSettings: TenantSetting;
  setTenantSettings: React.Dispatch<React.SetStateAction<TenantSetting>>;
  onCreateTenant: () => void;
  onTenantStatus: (status: Tenant["status"]) => void;
  onDeleteTenant: () => void;
  onSaveSettings: () => void;
  updateConfig: <K extends keyof AdminConfig>(key: K, value: AdminConfig[K]) => void;
}) {
  return (
    <div className="page-grid two">
      <section className="panel">
        <SectionHeader icon={ShieldCheck} title="Tenant 연결" caption="Backend UUID tenant를 생성하거나 기존 tenant id를 붙여 live API를 사용합니다." />
        <div className="form-grid">
          <label>
            현재 Tenant ID
            <input value={config.tenantId} onChange={(event) => updateConfig("tenantId", event.target.value)} placeholder="UUID tenant id" />
          </label>
          <div className={cx("pattern-result", isUuid(config.tenantId) ? "ok" : "fail")}>
            {isUuid(config.tenantId) ? "UUID format ready" : "Backend tenant APIs require a UUID value."}
          </div>
        </div>

        <div className="tenant-id-panel">
          <div className="tenant-id-header">
            <strong>발급된 Tenant ID</strong>
            <span>{tenants.length}개</span>
          </div>
          <div className="tenant-id-list">
            {tenants.length > 0 ? (
              tenants.map((item) => (
                <button
                  key={item.id}
                  className={cx("tenant-id-row", item.id === config.tenantId && "selected")}
                  onClick={() => updateConfig("tenantId", item.id)}
                >
                  <span>
                    <strong>{item.name}</strong>
                    <small>
                      {item.plan} · {item.status} · {formatRelative(tenantTimestamp(item))}
                    </small>
                  </span>
                  <code>{item.id}</code>
                </button>
              ))
            ) : (
              <div className="tenant-id-empty">조회된 tenant가 없습니다. Backend 연결 후 새로고침하거나 tenant를 생성하세요.</div>
            )}
          </div>
        </div>

        <div className="field-grid tenant-summary">
          <Field label="Name" value={tenant?.name ?? "Not loaded"} />
          <Field label="Business" value={tenant?.businessType ?? "-"} />
          <Field label="Plan" value={tenant?.plan ?? "-"} />
          <Field label="Status" value={tenant?.status ?? "-"} />
        </div>

        <div className="button-row">
          <button className="secondary-button" onClick={() => onTenantStatus("ACTIVE")} disabled={!tenant}>
            ACTIVE
          </button>
          <button className="secondary-button danger" onClick={() => onTenantStatus("SUSPENDED")} disabled={!tenant}>
            SUSPENDED
          </button>
          <button className="secondary-button danger" onClick={onDeleteTenant} disabled={!tenant || tenant.status === "DELETED"}>
            삭제
          </button>
        </div>
      </section>

      <section className="panel">
        <SectionHeader icon={KeyRound} title="Tenant 생성" caption="테스트 tenant를 만들고 생성된 UUID를 admin/widget 설정에 사용합니다." />
        <div className="form-grid">
          <label>
            이름
            <input value={tenantForm.name} onChange={(event) => setTenantForm((current) => ({ ...current, name: event.target.value }))} />
          </label>
          <label>
            비즈니스 유형
            <input
              value={tenantForm.businessType}
              onChange={(event) => setTenantForm((current) => ({ ...current, businessType: event.target.value }))}
            />
          </label>
          <label>
            Plan
            <select value={tenantForm.plan} onChange={(event) => setTenantForm((current) => ({ ...current, plan: event.target.value }))}>
              <option>FREE</option>
              <option>STARTER</option>
              <option>PRO</option>
              <option>BUSINESS</option>
            </select>
          </label>
          <button className="primary-button" onClick={onCreateTenant}>
            Tenant 생성
          </button>
        </div>
      </section>

      <section className="panel large">
        <SectionHeader icon={ShieldCheck} title="Tenant Settings" caption="PII 보관, handoff, 자동 학습 설정을 backend에 저장합니다." />
        <div className="form-grid settings-grid">
          <label>
            Locale
            <input
              value={tenantSettings.defaultLocale}
              onChange={(event) => setTenantSettings((current) => ({ ...current, defaultLocale: event.target.value }))}
            />
          </label>
          <label>
            Timezone
            <input
              value={tenantSettings.timezone}
              onChange={(event) => setTenantSettings((current) => ({ ...current, timezone: event.target.value }))}
            />
          </label>
          <label>
            Raw retention days
            <input
              type="number"
              value={tenantSettings.rawRetentionDays}
              onChange={(event) => setTenantSettings((current) => ({ ...current, rawRetentionDays: Number(event.target.value) }))}
            />
          </label>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={tenantSettings.handoffEnabled}
              onChange={(event) => setTenantSettings((current) => ({ ...current, handoffEnabled: event.target.checked }))}
            />
            Handoff enabled
          </label>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={tenantSettings.autoLearningEnabled}
              onChange={(event) => setTenantSettings((current) => ({ ...current, autoLearningEnabled: event.target.checked }))}
            />
            Auto learning candidate
          </label>
          <button className="primary-button" onClick={onSaveSettings}>
            Settings 저장
          </button>
        </div>
      </section>
    </div>
  );
}

function DashboardPage({
  conversations,
  messagesByConversation,
  creditBalance,
  documents,
  approvals
}: {
  conversations: Conversation[];
  messagesByConversation: Record<string, ConversationMessage[]>;
  creditBalance: CreditBalance;
  documents: KnowledgeDocument[];
  approvals: ApprovalRequest[];
}) {
  const stats = aggregateDashboardStats(conversations, messagesByConversation, approvals);
  const pendingApprovalCount = approvals.filter((approval) => approval.status === "PENDING").length;
  const usedRate = percentage(creditBalance.usedCredits, creditBalance.includedCredits + creditBalance.purchasedCredits);

  return (
    <div className="page-stack">
      <div className="kpi-grid">
        <KpiCard icon={MessageSquare} label="오늘 문의" value={stats.todayInquiries} trend={`${stats.totalConversations}개 상담 중`} tone="blue" />
        <KpiCard icon={Bot} label="AI 자동응답" value={`${stats.aiResponseRate}%`} trend={`${stats.aiMessages}개 AI 답변`} tone="green" />
        <KpiCard icon={UserRound} label="상담원 전환" value={stats.handoffCount} trend={`${stats.handoffRate}% handoff`} tone="amber" />
        <KpiCard icon={AlertTriangle} label="고위험 케이스" value={stats.highRiskCount} trend={`${stats.pendingHighRiskApprovals}건 승인 대기`} tone="red" />
        <KpiCard icon={CreditCard} label="Credit 사용률" value={`${usedRate}%`} trend={`${formatNumber(creditBalance.remainingCredits)} 남음`} tone="purple" />
      </div>

      <div className="dashboard-grid">
        <section className="panel large">
          <SectionHeader icon={Gauge} title="운영 현황" caption="문의량, 자동응답, handoff를 한 화면에서 확인합니다." />
          <div className="metric-rows">
            {[
              ["AI 답변 성공", stats.aiResponseRate, `${stats.aiMessages}/${stats.customerMessages} customer turns`],
              ["상담원 전환", stats.handoffRate, `${stats.handoffCount}/${stats.totalConversations} conversations`],
              ["승인 대기", stats.pendingApprovalRate, `${pendingApprovalCount}/${approvals.length} approvals`],
              ["PII 탐지", stats.piiDetectionRate, `${stats.piiMessages}/${stats.totalMessages} masked messages`]
            ].map(([label, value, caption]) => (
              <div className="metric-row" key={String(label)}>
                <div>
                  <strong>{label}</strong>
                  <span>{caption}</span>
                </div>
                <div className="bar-track">
                  <div style={{ width: `${value}%` }} />
                </div>
                <b>{value}%</b>
              </div>
            ))}
          </div>
        </section>

        <section className="panel">
          <SectionHeader icon={Activity} title="즉시 처리 큐" caption="상태 변화와 escalation을 우선 노출합니다." />
          <div className="queue-list">
            {conversations.slice(0, 4).map((conversation) => (
              <div className="queue-item" key={conversation.id}>
                <div>
                  <strong>{conversation.intent ?? "UNKNOWN"}</strong>
                  <span>{conversation.lastMessage ?? conversation.customerRef}</span>
                </div>
                <StatusPill value={conversation.status} />
              </div>
            ))}
          </div>
        </section>

        <section className="panel">
          <SectionHeader icon={BookOpen} title="Knowledge 상태" caption="승인된 문서만 RAG에 반영합니다." />
          <div className="compact-list">
            {documents.map((document) => (
              <div className="compact-item" key={document.id}>
                <span>{document.title}</span>
                <StatusPill value={document.status} />
              </div>
            ))}
          </div>
        </section>

        <section className="panel">
          <SectionHeader icon={ClipboardCheck} title="승인 대기" caption="Agent write action은 사람이 승인합니다." />
          <div className="approval-count">{pendingApprovalCount}</div>
          <p className="muted">FAQ 공개, 쿠폰/포인트, 환불 요청, 정책 변경은 approval gate를 거칩니다.</p>
        </section>
      </div>
    </div>
  );
}

function ConversationsPage({
  conversations,
  filter,
  setFilter,
  selectedConversation,
  selectedMessages,
  onSelect,
  onHandoff,
  onClose,
  rawReason,
  setRawReason,
  ingestText,
  setIngestText,
  onIngest,
  agentReplyText,
  setAgentReplyText,
  onAgentReply,
  assistQuestion,
  setAssistQuestion,
  assistResult,
  assistLoading,
  onAgentAssistAsk,
  revealedRawMessageIds,
  labResult,
  onPiiAccessAudit
}: {
  conversations: Conversation[];
  filter: { status: string; channel: string; risk: string; query: string };
  setFilter: (filter: { status: string; channel: string; risk: string; query: string }) => void;
  selectedConversation?: Conversation;
  selectedMessages: ConversationMessage[];
  onSelect: (conversationId: string) => void;
  onHandoff: (conversationId: string) => void;
  onClose: (conversationId: string) => void;
  rawReason: string;
  setRawReason: (reason: string) => void;
  ingestText: string;
  setIngestText: (value: string) => void;
  onIngest: () => void;
  agentReplyText: string;
  setAgentReplyText: (value: string) => void;
  onAgentReply: () => void;
  assistQuestion: string;
  setAssistQuestion: (value: string) => void;
  assistResult: AgentAssistResponse | null;
  assistLoading: boolean;
  onAgentAssistAsk: () => void;
  revealedRawMessageIds: Set<string>;
  labResult: string;
  onPiiAccessAudit: (messageId: string, reason: string) => void;
}) {
  const filtered = conversations.filter((conversation) => {
    const matchesStatus = filter.status === "ALL" || conversation.status === filter.status;
    const matchesChannel = filter.channel === "ALL" || conversation.channel === filter.channel;
    const matchesRisk = filter.risk === "ALL" || conversation.riskLevel === filter.risk;
    const matchesQuery =
      !filter.query ||
      `${conversation.id} ${conversation.customerRef ?? ""} ${conversation.lastMessage ?? ""} ${conversation.intent ?? ""}`
        .toLowerCase()
        .includes(filter.query.toLowerCase());
    return matchesStatus && matchesChannel && matchesRisk && matchesQuery;
  });
  const revealableMessages = selectedMessages.filter((message) => hasRawPii(message));
  const nextRawMessage = revealableMessages.find((message) => !revealedRawMessageIds.has(message.id)) ?? revealableMessages[0];

  return (
    <div className="inbox-grid">
      <section className="panel inbox-list">
        <div className="filter-row">
          <label className="search-box">
            <Search size={16} />
            <input
              placeholder="상담, 고객, intent 검색"
              value={filter.query}
              onChange={(event) => setFilter({ ...filter, query: event.target.value })}
            />
          </label>
          <select value={filter.status} onChange={(event) => setFilter({ ...filter, status: event.target.value })}>
            <option value="ALL">All status</option>
            <option value="OPEN">OPEN</option>
            <option value="AI_PROCESSING">AI_PROCESSING</option>
            <option value="HANDOFF">HANDOFF</option>
            <option value="CLOSED">CLOSED</option>
          </select>
          <select value={filter.channel} onChange={(event) => setFilter({ ...filter, channel: event.target.value })}>
            <option value="ALL">All channels</option>
            <option value="WEB_CHAT">WEB_CHAT</option>
            <option value="EMAIL">EMAIL</option>
            <option value="NAVER">NAVER</option>
            <option value="KAKAO">KAKAO</option>
          </select>
          <span className="live-pill">
            <Radio size={14} />
            Live 3s
          </span>
        </div>
        <div className="conversation-list">
          {filtered.map((conversation) => (
            <button
              key={conversation.id}
              className={cx("conversation-row", selectedConversation?.id === conversation.id && "selected")}
              onClick={() => onSelect(conversation.id)}
            >
              <div className="row-topline">
                <strong>{conversation.customerRef ?? conversation.id}</strong>
                <RiskPill value={conversation.riskLevel ?? "LOW"} />
              </div>
              <span>{conversation.lastMessage ?? conversation.externalConversationId ?? "No message preview"}</span>
              <div className="row-meta">
                <StatusPill value={conversation.status} />
                <small>{conversation.channel}</small>
                <small>{formatRelative(conversation.updatedAt)}</small>
              </div>
            </button>
          ))}
        </div>
      </section>

      <section className="panel thread-panel">
        {selectedConversation ? (
          <>
            <div className="thread-header">
              <div>
                <p className="eyebrow">{selectedConversation.channel}</p>
                <h2>{selectedConversation.customerRef ?? selectedConversation.id}</h2>
              </div>
              <div className="button-row">
                <button className="secondary-button" onClick={() => onHandoff(selectedConversation.id)}>
                  상담원 전환
                </button>
                <button className="secondary-button danger" onClick={() => onClose(selectedConversation.id)}>
                  종료
                </button>
              </div>
            </div>
            <div className="message-list">
              {selectedMessages.map((message) => (
                <MessageBubble key={message.id} message={message} revealRaw={revealedRawMessageIds.has(message.id)} />
              ))}
            </div>
            <div className="agent-reply-panel">
              <div className="composer-title">
                <UserRound size={16} />
                <strong>상담원 답변</strong>
                <span>{selectedConversation.status === "HANDOFF" ? "AI 대신 고객에게 전송" : "전송 시 상담원 전환 후 고객에게 전송"}</span>
              </div>
              <textarea
                value={agentReplyText}
                onChange={(event) => setAgentReplyText(event.target.value)}
                placeholder="고객에게 보낼 상담원 답변"
              />
              <button className="primary-button" onClick={onAgentReply} disabled={!agentReplyText.trim()}>
                <Send size={16} />
                상담원 답변 보내기
              </button>
            </div>
            <div className="customer-test-panel">
              <div className="composer-title">
                <MessageSquare size={16} />
                <strong>고객 메시지 테스트</strong>
                <span>Widget 고객 입력을 Admin에서 시뮬레이션합니다.</span>
              </div>
              <textarea
                value={ingestText}
                onChange={(event) => setIngestText(event.target.value)}
                placeholder="고객이 widget에서 보낼 질문을 입력"
              />
              <div className="composer-actions">
                <span>WEB_CHAT / backend ingest</span>
                <button className="secondary-button customer-send-button" onClick={onIngest} disabled={!ingestText.trim()}>
                  <Send size={16} />
                  고객 메시지로 보내기
                </button>
              </div>
            </div>
            {labResult ? <pre className="result-box">{labResult}</pre> : null}
          </>
        ) : (
          <EmptyState icon={Inbox} title="상담을 선택하세요" description="왼쪽 목록에서 상담을 선택하면 메시지와 AI 근거를 확인할 수 있습니다." />
        )}
      </section>

      <aside className="panel context-panel">
        <SectionHeader icon={FileText} title="상담 컨텍스트" caption="Agent route, evidence, PII access guard" />
        {selectedConversation ? (
          <div className="context-stack">
            <Field label="Intent" value={selectedConversation.intent ?? "UNKNOWN"} />
            <Field label="Assigned" value={selectedConversation.assignedAgentId ?? "Unassigned"} />
            <Field label="SLA" value={`${selectedConversation.slaMinutes ?? 0} min since last action`} />
            <div className="conversation-context-box">
              <div className="context-box-header">
                <strong>현재 상담 기록</strong>
                <span>masked only · {selectedMessages.length}건</span>
              </div>
              <ConversationContextTimeline messages={selectedMessages} />
            </div>
            <div className="evidence-list">
              <strong>AI evidence</strong>
              <span>refund_policy_v12 / chunk_003 / score 0.92</span>
              <span>delivery_policy_v7 / chunk_011 / score 0.84</span>
            </div>
            <div className="agent-assist-panel">
              <div className="composer-title">
                <Bot size={16} />
                <strong>상담원 전용 LLM</strong>
                <span>고객에게 전송되지 않는 내부 질의 · masked 상담 기록 포함</span>
              </div>
              <textarea
                value={assistQuestion}
                onChange={(event) => setAssistQuestion(event.target.value)}
                placeholder="정책, 보상 기준, 답변 초안 등을 내부적으로 질문"
              />
              <button className="secondary-button" onClick={onAgentAssistAsk} disabled={assistLoading || !assistQuestion.trim()}>
                {assistLoading ? "질의 중..." : "LLM에 내부 질문"}
              </button>
              {assistResult ? (
                <div className="assist-result">
                  <strong>{assistResult.handlingType ?? "LLM_ANSWER"}</strong>
                  <p>{assistResult.answer}</p>
                  {typeof assistResult.confidence === "number" ? <small>confidence {Math.round(assistResult.confidence * 100)}%</small> : null}
                </div>
              ) : null}
            </div>
            <div className="secure-box">
              <Lock size={18} />
              <div>
                <strong>원본 개인정보 조회</strong>
                <span>권한과 사유가 있어야 하며 audit log가 남습니다.</span>
              </div>
            </div>
            <textarea
              className="reason-input"
              placeholder="조회 사유 입력"
              value={rawReason}
              onChange={(event) => setRawReason(event.target.value)}
            />
            <button
              className="secondary-button"
              disabled={revealableMessages.length === 0}
              onClick={() => nextRawMessage && onPiiAccessAudit(nextRawMessage.id, rawReason)}
            >
              원본 개인정보 조회
            </button>
            {revealableMessages.length === 0 ? (
              <small className="context-hint">현재 상담에 조회 가능한 원본 개인정보 메시지가 없습니다.</small>
            ) : rawReason.trim().length < 8 ? (
              <small className="context-hint">버튼 클릭 시 사유가 8자 미만이면 audit 저장 전에 안내합니다.</small>
            ) : (
              <small className="context-hint">
                다음 대상: {senderLabel(nextRawMessage?.senderType ?? "CUSTOMER")} · {nextRawMessage ? formatTime(nextRawMessage.createdAt) : "-"}
              </small>
            )}
          </div>
        ) : null}
      </aside>
    </div>
  );
}

function KnowledgePage({
  api,
  documents,
  setDocuments
}: {
  api: BackendApi;
  documents: KnowledgeDocument[];
  setDocuments: React.Dispatch<React.SetStateAction<KnowledgeDocument[]>>;
}) {
  const [title, setTitle] = useState("신규 FAQ 문서");
  const [docType, setDocType] = useState("상품 FAQ");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState("");

  function addDocument() {
    setDocuments((current) => [
      {
        id: `doc_local_${Date.now()}`,
        title,
        docType,
        visibility: "internal_only",
        version: "draft",
        status: "DRAFT",
        chunkCount: 0,
        updatedAt: new Date().toISOString()
      },
      ...current
    ]);
  }

  async function uploadAndIndexDocument() {
    if (!selectedFile) {
      setUploadResult("파일을 먼저 선택하세요.");
      return;
    }

    const localId = `doc_indexing_${Date.now()}`;
    setUploading(true);
    setUploadResult("문서를 backend에 업로드하고 Chroma DB 색인을 요청하는 중입니다...");
    setDocuments((current) => [
      {
        id: localId,
        title,
        docType,
        visibility: "internal_only",
        version: "uploading",
        status: "INDEXING",
        chunkCount: 0,
        fileName: selectedFile.name,
        updatedAt: new Date().toISOString()
      },
      ...current
    ]);

    try {
      const indexed = await api.uploadAndIndexKnowledgeDocument({ title, docType, file: selectedFile });
      setDocuments((current) =>
        current.map((document) =>
          document.id === localId
            ? {
                ...document,
                id: `doc_${indexed.documentId}`,
                documentId: indexed.documentId,
                title: indexed.title,
                docType: indexed.docType,
                visibility: "customer_public",
                version: "indexed",
                status: indexed.status,
                chunkCount: indexed.chunkCount,
                fileName: indexed.fileName,
                sampleChunks: indexed.sampleChunks,
                updatedAt: new Date().toISOString()
              }
            : document
        )
      );
      setUploadResult(`Chroma DB 색인 완료: documentId ${indexed.documentId}, ${indexed.chunkCount} chunks`);
      setSelectedFile(null);
    } catch (error) {
      setDocuments((current) =>
        current.map((document) =>
          document.id === localId
            ? {
                ...document,
                status: "DRAFT",
                version: "failed",
                updatedAt: new Date().toISOString()
              }
            : document
        )
      );
      setUploadResult(error instanceof Error ? `색인 실패: ${error.message}` : "색인 실패");
    } finally {
      setUploading(false);
    }
  }

  function transitionDocument(id: string, status: KnowledgeDocument["status"]) {
    setDocuments((current) =>
      current.map((document) =>
        document.id === id
          ? {
              ...document,
              status,
              visibility: status === "APPROVED" || status === "READY" ? "customer_public" : document.visibility,
              chunkCount: status === "READY" ? Math.max(document.chunkCount, 8) : document.chunkCount,
              updatedAt: new Date().toISOString()
            }
          : document
      )
    );
  }

  return (
    <div className="page-grid two">
      <section className="panel">
        <SectionHeader icon={Upload} title="문서 업로드 테스트" caption="파일을 backend에 업로드한 뒤 ai-fastapi를 통해 Chroma DB에 색인합니다." />
        <div className="form-grid">
          <label>
            문서 제목
            <input value={title} onChange={(event) => setTitle(event.target.value)} />
          </label>
          <label>
            문서 유형
            <select value={docType} onChange={(event) => setDocType(event.target.value)}>
              <option>배송 정책</option>
              <option>교환 정책</option>
              <option>반품 정책</option>
              <option>환불 정책</option>
              <option>상품 FAQ</option>
              <option>보상 정책</option>
            </select>
          </label>
          <label>
            파일
            <input
              type="file"
              accept=".txt,.md,.csv,.pdf,text/plain,text/markdown,text/csv,application/pdf"
              onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
            />
          </label>
          <button className="primary-button" onClick={() => void uploadAndIndexDocument()} disabled={uploading || !selectedFile}>
            <Upload size={16} />
            {uploading ? "Chroma 색인 중..." : "Chroma DB 색인"}
          </button>
          <button className="secondary-button" onClick={addDocument}>
            Draft만 생성
          </button>
          {uploadResult ? <pre className="result-box">{uploadResult}</pre> : null}
        </div>
      </section>

      <section className="panel">
        <SectionHeader icon={BookOpen} title="문서 상태" caption="승인 전 문서는 RAG에 반영하지 않습니다." />
        <div className="data-table">
          <div className="table-row header">
            <span>문서</span>
            <span>상태</span>
            <span>Chunk</span>
            <span>작업</span>
          </div>
          {documents.map((document) => (
            <div className="table-row" key={document.id}>
              <span>
                <strong>{document.title}</strong>
                <small>{document.docType} / {document.version}{document.fileName ? ` / ${document.fileName}` : ""}</small>
              </span>
              <StatusPill value={document.status} />
              <span>{document.chunkCount}</span>
              <span className="button-row">
                <button className="tiny-button" onClick={() => transitionDocument(document.id, "APPROVED")}>
                  승인
                </button>
                <button className="tiny-button" onClick={() => transitionDocument(document.id, "READY")}>
                  색인
                </button>
              </span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

function FaqCandidatePage({
  candidates,
  setCandidates
}: {
  candidates: FaqCandidate[];
  setCandidates: React.Dispatch<React.SetStateAction<FaqCandidate[]>>;
}) {
  function updateStatus(id: string, status: FaqCandidate["status"]) {
    setCandidates((current) => current.map((candidate) => (candidate.id === id ? { ...candidate, status } : candidate)));
  }

  return (
    <div className="card-grid">
      {candidates.map((candidate) => (
        <section className="panel" key={candidate.id}>
          <div className="row-topline">
            <RiskPill value={candidate.riskLevel} />
            <StatusPill value={candidate.status} />
          </div>
          <h2>{candidate.question}</h2>
          <p>{candidate.answer}</p>
          <div className="field-grid">
            <Field label="반복 질문" value={`${candidate.repeatCount}건`} />
            <Field label="Intent" value={candidate.sourceIntent} />
          </div>
          <div className="button-row">
            <button className="primary-button" onClick={() => updateStatus(candidate.id, "APPROVED")}>
              승인
            </button>
            <button className="secondary-button danger" onClick={() => updateStatus(candidate.id, "REJECTED")}>
              반려
            </button>
          </div>
        </section>
      ))}
    </div>
  );
}

function ApprovalPage({
  approvals,
  onCreateApproval,
  onResolveApproval
}: {
  approvals: ApprovalRequest[];
  onCreateApproval: () => void;
  onResolveApproval: (approvalId: string, status: ApprovalRequest["status"]) => void;
}) {
  return (
    <section className="panel">
      <SectionHeader icon={ClipboardCheck} title="Approval Gate" caption="Agent가 제안한 write action은 여기에서 승인/반려합니다." />
      <div className="button-row section-actions">
        <button className="primary-button" onClick={onCreateApproval}>
          테스트 승인 요청 생성
        </button>
      </div>
      <div className="data-table approvals-table">
        <div className="table-row header">
          <span>요청</span>
          <span>위험도</span>
          <span>상태</span>
          <span>작업</span>
        </div>
        {approvals.map((approval) => (
          <div className="table-row" key={approval.id}>
            <span>
              <strong>{approval.requestType}</strong>
              <small>{approval.proposedAction}</small>
              <small>{approval.reason}</small>
            </span>
            <RiskPill value={approval.riskLevel} />
            <StatusPill value={approval.status} />
            <span className="button-row">
              <button className="tiny-button" onClick={() => onResolveApproval(approval.id, "APPROVED")}>
                승인
              </button>
              <button className="tiny-button danger" onClick={() => onResolveApproval(approval.id, "REJECTED")}>
                반려
              </button>
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}

function BillingPage({
  creditBalance,
  creditLedger,
  creditInitForm,
  setCreditInitForm,
  onInitializeCredit
}: {
  creditBalance: CreditBalance;
  creditLedger: CreditLedger[];
  creditInitForm: { planId: string; includedCredits: number };
  setCreditInitForm: React.Dispatch<React.SetStateAction<{ planId: string; includedCredits: number }>>;
  onInitializeCredit: () => void;
}) {
  const total = creditBalance.includedCredits + creditBalance.purchasedCredits;
  const usedRate = percentage(creditBalance.usedCredits, total);
  const ledger = creditLedger.map((entry) => [
    entry.eventType,
    entry.messageId ?? entry.conversationId ?? "Backend ledger",
    entry.settledCredit ?? entry.reservedCredit ?? 0,
    entry.status,
    entry.createdAt
  ]);

  return (
    <div className="page-grid two">
      <section className="panel">
        <SectionHeader icon={CreditCard} title="CS Credit" caption="고객에게는 모델명이나 vendor 원가를 노출하지 않습니다." />
        <div className="credit-meter">
          <div style={{ width: `${usedRate}%` }} />
        </div>
        <div className="credit-numbers">
          <Field label="Plan" value={creditBalance.planId} />
          <Field label="사용" value={formatNumber(creditBalance.usedCredits)} />
          <Field label="잔여" value={formatNumber(creditBalance.remainingCredits)} />
          <Field label="상태" value={creditBalance.status} />
          <Field label="갱신" value={formatTime(creditBalance.updatedAt)} />
        </div>
        <div className="inline-form credit-init-form">
          <input value={creditInitForm.planId} onChange={(event) => setCreditInitForm((current) => ({ ...current, planId: event.target.value }))} />
          <input
            type="number"
            value={creditInitForm.includedCredits}
            onChange={(event) => setCreditInitForm((current) => ({ ...current, includedCredits: Number(event.target.value) }))}
          />
          <button className="secondary-button" onClick={onInitializeCredit}>
            Credit 초기화
          </button>
        </div>
      </section>
      <section className="panel">
        <SectionHeader icon={Activity} title="Usage Events" caption="message ingest마다 settled ledger가 실시간 기록됩니다." />
        <div className="data-table">
          {ledger.length > 0 ? (
            ledger.map(([event, label, credits, status, createdAt], index) => (
              <div className="table-row" key={`${event}-${label}-${createdAt}-${index}`}>
                <span>
                  <strong>{event}</strong>
                  <small>{label}</small>
                </span>
                <span>{credits} credits</span>
                <span>{formatTime(String(createdAt))}</span>
                <StatusPill value={String(status)} />
              </div>
            ))
          ) : (
            <div className="table-row">
              <span>
                <strong>아직 사용 이벤트가 없습니다.</strong>
                <small>widget 또는 admin 고객 메시지 테스트로 메시지를 보내면 ledger가 생성됩니다.</small>
              </span>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

function KeysPage({
  config,
  apiKeys,
  newApiKey,
  setNewApiKey,
  onCreateApiKey,
  onSuspendApiKey,
  onRevokeApiKey,
  notify
}: {
  config: AdminConfig;
  apiKeys: TenantApiKey[];
  newApiKey: string;
  setNewApiKey: (value: string) => void;
  onCreateApiKey: () => void;
  onSuspendApiKey: (apiKeyId: string) => void;
  onRevokeApiKey: (apiKeyId: string) => void;
  notify: (message: string) => void;
}) {
  const snippet = `<script src="https://cdn.yourservice.com/widget-loader.js" data-tenant-id="${config.tenantId}" data-widget-key="${config.apiKey}" data-position="bottom-right"></script>`;

  function copySnippet() {
    void navigator.clipboard?.writeText(snippet);
    notify("위젯 삽입 코드를 클립보드에 복사했습니다.");
  }

  return (
    <div className="page-grid two">
      <section className="panel">
        <SectionHeader icon={KeyRound} title="API Key 관리" caption="원문 key는 저장하지 않고 hash만 표시합니다." />
        <div className="inline-form">
          <input value={newApiKey} onChange={(event) => setNewApiKey(event.target.value)} />
          <button className="primary-button" onClick={onCreateApiKey}>
            생성
          </button>
        </div>
        <div className="data-table">
          {apiKeys.map((key) => (
            <div className="table-row" key={key.id}>
              <span>
                <strong>{key.id}</strong>
                <small>{key.apiKeyHash}</small>
              </span>
              <StatusPill value={key.status} />
              <span className="button-row">
                <button className="tiny-button" onClick={() => onSuspendApiKey(key.id)}>
                  중지
                </button>
                <button className="tiny-button danger" onClick={() => onRevokeApiKey(key.id)}>
                  폐기
                </button>
              </span>
            </div>
          ))}
        </div>
      </section>
      <section className="panel">
        <SectionHeader icon={Radio} title="채널 및 위젯 코드" caption="MVP는 Web Chat channel부터 검증합니다." />
        <pre className="code-box">{snippet}</pre>
        <button className="secondary-button" onClick={copySnippet}>
          <Copy size={16} />
          코드 복사
        </button>
        <div className="compact-list channel-list">
          {channels.map((channel) => (
            <div className="compact-item" key={channel.key}>
              <span>
                <strong>{channel.name}</strong>
                <small>{channel.note}</small>
              </span>
              <StatusPill value={channel.status} />
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

function AgentSettingsPage({
  features,
  onToggleFeature
}: {
  features: FeatureFlag[];
  onToggleFeature: (featureName: string, enabled: boolean) => void;
}) {
  function toggleFeature(name: string) {
    const feature = features.find((item) => item.name === name);
    if (feature && !feature.required) {
      onToggleFeature(name, !feature.enabled);
    }
  }

  return (
    <section className="panel">
      <SectionHeader icon={Bot} title="Agent Feature Gates" caption="프롬프트가 아니라 서버 feature gate로 실행 가능 여부를 강제합니다." />
      <div className="feature-grid">
        {features.map((feature) => (
          <button
            key={feature.name}
            className={cx("feature-tile", feature.enabled && "enabled", feature.required && "required")}
            onClick={() => toggleFeature(feature.name)}
            disabled={feature.required}
          >
            <div>
              <strong>{feature.label}</strong>
              <span>{feature.description}</span>
            </div>
            <span className="toggle-track">
              <span />
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}

function PiiPolicyPage({
  settings,
  setSettings,
  patternState,
  setPatternState,
  auditLogs,
  onSaveSettings
}: {
  settings: TenantSetting;
  setSettings: React.Dispatch<React.SetStateAction<TenantSetting>>;
  patternState: { entityType: string; pattern: string; testText: string };
  setPatternState: React.Dispatch<React.SetStateAction<{ entityType: string; pattern: string; testText: string }>>;
  auditLogs: AuditLog[];
  onSaveSettings: () => void;
}) {
  const patternResult = useMemo(() => {
    try {
      const regex = new RegExp(patternState.pattern, "g");
      const matches = patternState.testText.match(regex) ?? [];
      return { valid: true, matches, error: "" };
    } catch (error) {
      return { valid: false, matches: [], error: error instanceof Error ? error.message : "Invalid pattern" };
    }
  }, [patternState]);

  return (
    <div className="page-grid two">
      <section className="panel">
        <SectionHeader icon={ShieldCheck} title="PII 정책" caption="마스킹 자체는 끌 수 없고 보관/조회 정책만 조정합니다." />
        <div className="form-grid">
          <label>
            원본 보관 기간
            <input
              type="number"
              value={settings.rawRetentionDays}
              onChange={(event) => setSettings((current) => ({ ...current, rawRetentionDays: Number(event.target.value) }))}
            />
          </label>
          <label>
            Locale
            <input
              value={settings.defaultLocale}
              onChange={(event) => setSettings((current) => ({ ...current, defaultLocale: event.target.value }))}
            />
          </label>
          <label>
            Timezone
            <input value={settings.timezone} onChange={(event) => setSettings((current) => ({ ...current, timezone: event.target.value }))} />
          </label>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={settings.handoffEnabled}
              onChange={(event) => setSettings((current) => ({ ...current, handoffEnabled: event.target.checked }))}
            />
            상담원 전환 허용
          </label>
          <label className="checkbox-row disabled">
            <input type="checkbox" checked readOnly />
            PII Shield 필수
          </label>
          <button className="primary-button" onClick={onSaveSettings}>
            PII 정책 저장
          </button>
        </div>
      </section>
      <section className="panel">
        <SectionHeader icon={Search} title="Custom Pattern 테스트" caption="주문번호/티켓번호 등 tenant별 패턴을 사전 검증합니다." />
        <div className="form-grid">
          <label>
            Entity
            <input
              value={patternState.entityType}
              onChange={(event) => setPatternState((current) => ({ ...current, entityType: event.target.value }))}
            />
          </label>
          <label>
            Regex
            <input value={patternState.pattern} onChange={(event) => setPatternState((current) => ({ ...current, pattern: event.target.value }))} />
          </label>
          <label>
            Test text
            <textarea
              value={patternState.testText}
              onChange={(event) => setPatternState((current) => ({ ...current, testText: event.target.value }))}
            />
          </label>
        </div>
        <div className={cx("pattern-result", patternResult.valid ? "ok" : "fail")}>
          {patternResult.valid ? `Matches: ${patternResult.matches.join(", ") || "none"}` : patternResult.error}
        </div>
        <div className="compact-list audit-preview">
          {auditLogs.slice(0, 4).map((log) => (
            <div className="compact-item" key={log.id}>
              <span>
                <strong>{log.action}</strong>
                <small>{log.reason ?? log.resourceId ?? "audit log"}</small>
              </span>
              <small>{formatTime(log.createdAt)}</small>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

function ApiLabPage({
  api,
  config,
  ingestText,
  setIngestText,
  onIngest,
  labResult
}: {
  api: BackendApi;
  config: AdminConfig;
  ingestText: string;
  setIngestText: (value: string) => void;
  onIngest: () => void;
  labResult: string;
}) {
  const [aiResult, setAiResult] = useState("");
  const endpoints = [
    ["POST", "/api/v1/tenants", "Tenant 생성"],
    ["GET", "/api/v1/tenants", "발급된 Tenant 전체 조회"],
    ["GET", "/api/v1/tenants/{tenantId}", "Tenant 조회"],
    ["PATCH", "/api/v1/tenants/{tenantId}/status", "Tenant 상태 변경"],
    ["DELETE", "/api/v1/tenants/{tenantId}", "Tenant 삭제 상태 전환"],
    ["GET/PATCH", "/api/v1/tenants/{tenantId}/settings", "Tenant 설정 조회/저장"],
    ["GET/PATCH", "/api/v1/tenants/{tenantId}/features", "Feature Gate 조회/토글"],
    ["GET/POST", "/api/v1/tenants/{tenantId}/api-keys", "API Key 관리"],
    ["POST", "/api/v1/messages/ingest", "API Key 검증, PII, Agent, 메시지 저장"],
    ["GET", "/api/v1/conversations?tenantId=...", "상담 목록"],
    ["GET", "/api/v1/conversations/{id}/messages", "상담 메시지"],
    ["POST", "/api/v1/conversations/{id}/handoff", "상담원 전환"],
    ["POST", "/api/v1/conversations/{id}/close", "상담 종료"],
    ["GET/POST", "/api/v1/billing/credits/{tenantId}", "Credit 잔액/초기화"],
    ["GET", "/api/v1/billing/ledger/{tenantId}", "Credit ledger"],
    ["GET/POST", "/api/v1/approvals", "승인 요청 조회/생성"],
    ["POST", "/api/v1/approvals/{id}/approve|reject", "승인/반려"],
    ["GET/POST", "/api/v1/audit", "감사 로그 조회/PII access 기록"],
    ["GET", "/test/ai/index", "FastAPI 문서 색인 smoke test"],
    ["GET", "/test/ai/ask", "FastAPI RAG ask smoke test"]
  ];

  async function runAiTest(kind: "index" | "ask") {
    setAiResult("Running AI smoke test...");
    try {
      const result = kind === "index" ? await api.testAiIndex() : await api.testAiAsk();
      setAiResult(JSON.stringify(result, null, 2));
    } catch (error) {
      setAiResult(error instanceof Error ? error.message : "AI smoke test failed.");
    }
  }

  return (
    <div className="page-grid two">
      <section className="panel">
        <SectionHeader icon={PlugZap} title="Message Ingest Test" caption="Widget과 같은 payload로 backend 파이프라인을 직접 검증합니다." />
        <div className="request-preview">
          <Field label="Base URL" value={config.baseUrl} />
          <Field label="Tenant" value={config.tenantId} />
          <Field label="Customer" value={config.customerId} />
        </div>
        <textarea className="lab-textarea" value={ingestText} onChange={(event) => setIngestText(event.target.value)} />
        <button className="primary-button" onClick={onIngest}>
          <Send size={16} />
          POST /messages/ingest
        </button>
        {labResult ? <pre className="result-box">{labResult}</pre> : null}
        <div className="button-row section-actions">
          <button className="secondary-button" onClick={() => void runAiTest("index")}>
            GET /test/ai/index
          </button>
          <button className="secondary-button" onClick={() => void runAiTest("ask")}>
            GET /test/ai/ask
          </button>
        </div>
        {aiResult ? <pre className="result-box">{aiResult}</pre> : null}
      </section>
      <section className="panel">
        <SectionHeader icon={FileText} title="Backend Contract" caption="현재 frontend가 붙는 실제 endpoint 목록입니다." />
        <div className="endpoint-list">
          {endpoints.map(([method, path, description]) => (
            <div className="endpoint-item" key={path}>
              <span className="method">{method}</span>
              <code>{path}</code>
              <small>{description}</small>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

function KpiCard({ icon: Icon, label, value, trend, tone }: { icon: LucideIcon; label: string; value: string | number; trend: string; tone: string }) {
  return (
    <section className={cx("kpi-card", tone)}>
      <div className="kpi-icon">
        <Icon size={20} />
      </div>
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{trend}</small>
    </section>
  );
}

function ConversationContextTimeline({ messages }: { messages: ConversationMessage[] }) {
  const visibleMessages = messages.slice(-12);
  if (visibleMessages.length === 0) {
    return <span className="context-empty">현재 선택된 상담에 저장된 메시지가 없습니다.</span>;
  }

  return (
    <div className="context-message-list">
      {visibleMessages.map((message) => (
        <div key={message.id} className="context-message-item">
          <div>
            <strong>{senderLabel(message.senderType)}</strong>
            <time>{formatTime(message.createdAt)}</time>
            {message.hasPii ? <span>PII {message.piiDetectedCount}</span> : null}
          </div>
          <p>{message.maskedMessage}</p>
        </div>
      ))}
    </div>
  );
}

function MessageBubble({ message, revealRaw }: { message: ConversationMessage; revealRaw: boolean }) {
  const isCustomer = message.senderType === "CUSTOMER";
  const showRaw = revealRaw && hasRawPii(message);
  return (
    <div className={cx("message-bubble", isCustomer ? "customer" : "agent", showRaw && "raw-visible")}>
      <div className="message-meta">
        <span>{senderLabel(message.senderType)}</span>
        <time>{formatTime(message.createdAt)}</time>
        {message.hasPii ? <span className="pii-chip">PII {message.piiDetectedCount}</span> : null}
        {showRaw ? <span className="raw-chip">원본 조회됨</span> : null}
      </div>
      <p>{showRaw ? message.rawMessageEncrypted : message.maskedMessage}</p>
    </div>
  );
}

function SectionHeader({ icon: Icon, title, caption }: { icon: LucideIcon; title: string; caption: string }) {
  return (
    <div className="section-header">
      <div className="section-icon">
        <Icon size={18} />
      </div>
      <div>
        <h2>{title}</h2>
        <p>{caption}</p>
      </div>
    </div>
  );
}

function Field({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="field">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function EmptyState({ icon: Icon, title, description }: { icon: LucideIcon; title: string; description: string }) {
  return (
    <div className="empty-state">
      <Icon size={28} />
      <strong>{title}</strong>
      <span>{description}</span>
    </div>
  );
}

function StatusDot({ status }: { status: string }) {
  return <span className={cx("status-dot", status.toLowerCase())} />;
}

function StatusPill({ value }: { value: string }) {
  return <span className={cx("status-pill", value.toLowerCase())}>{value}</span>;
}

function RiskPill({ value }: { value: RiskLevel }) {
  return <span className={cx("risk-pill", value.toLowerCase())}>{value}</span>;
}

function ThemeToggleButton({ themeMode, onToggle }: { themeMode: ThemeMode; onToggle: () => void }) {
  const Icon = themeMode === "dark" ? Sun : Moon;
  const label = themeMode === "dark" ? "Light theme" : "Dark theme";
  return (
    <button className="icon-button theme-toggle" onClick={onToggle} aria-label={label} title={label}>
      <Icon size={18} />
    </button>
  );
}

function loadConfig(): AdminConfig {
  try {
    const stored = localStorage.getItem("aics-admin-config");
    const parsed = stored ? ({ ...defaultConfig, ...JSON.parse(stored) } as AdminConfig) : defaultConfig;
    return normalizeStoredConfig(parsed);
  } catch {
    return defaultConfig;
  }
}

function normalizeStoredConfig(config: AdminConfig): AdminConfig {
  return {
    ...config,
    tenantId: !isUuid(config.tenantId) || config.tenantId === "mall_001" ? defaultConfig.tenantId : config.tenantId,
    apiKey: !config.apiKey || config.apiKey === "dev-widget-key" ? defaultConfig.apiKey : config.apiKey
  };
}

function getInitialThemeMode(storageKey: string): ThemeMode {
  const stored = localStorage.getItem(storageKey);
  if (stored === "light" || stored === "dark") {
    return stored;
  }
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function enrichConversations(conversations: Conversation[]): Conversation[] {
  return conversations
    .map(enrichConversation)
    .sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime());
}

function sortTenants(tenants: Tenant[]): Tenant[] {
  return [...tenants].sort((a, b) => new Date(tenantTimestamp(b)).getTime() - new Date(tenantTimestamp(a)).getTime());
}

function tenantTimestamp(tenant: Tenant): string {
  return tenant.createdAt ?? tenant.updatedAt ?? new Date(0).toISOString();
}

function aggregateDashboardStats(
  conversations: Conversation[],
  messagesByConversation: Record<string, ConversationMessage[]>,
  approvals: ApprovalRequest[]
) {
  const messages = conversations.flatMap((conversation) => messagesByConversation[conversation.id] ?? []);
  const customerMessages = messages.filter((message) => message.senderType === "CUSTOMER");
  const aiMessages = messages.filter((message) => message.senderType === "AI" || message.aiGenerated);
  const todayCustomerMessages = customerMessages.filter((message) => isToday(message.createdAt));
  const todayConversations = conversations.filter((conversation) => isToday(conversation.createdAt));
  const handoffCount = conversations.filter((conversation) => conversation.status === "HANDOFF").length;
  const highRiskCount = conversations.filter((conversation) => conversation.riskLevel === "HIGH").length;
  const pendingApprovals = approvals.filter((approval) => approval.status === "PENDING");
  const piiMessages = messages.filter((message) => message.hasPii).length;

  return {
    totalConversations: conversations.length,
    totalMessages: messages.length,
    customerMessages: customerMessages.length,
    aiMessages: aiMessages.length,
    todayInquiries: todayCustomerMessages.length || todayConversations.length,
    aiResponseRate: percentage(aiMessages.length, customerMessages.length),
    handoffCount,
    handoffRate: percentage(handoffCount, conversations.length),
    highRiskCount,
    pendingHighRiskApprovals: pendingApprovals.filter((approval) => approval.riskLevel === "HIGH").length,
    pendingApprovalRate: percentage(pendingApprovals.length, approvals.length),
    piiMessages,
    piiDetectionRate: percentage(piiMessages, messages.length)
  };
}

function isToday(value?: string | null) {
  if (!value) return false;
  const date = new Date(value);
  const today = new Date();
  return (
    date.getFullYear() === today.getFullYear() &&
    date.getMonth() === today.getMonth() &&
    date.getDate() === today.getDate()
  );
}

function enrichConversation(conversation: Conversation): Conversation {
  return {
    ...conversation,
    intent: conversation.intent ?? inferIntent(conversation),
    riskLevel: conversation.riskLevel ?? inferRisk(conversation),
    lastMessage: conversation.lastMessage ?? conversation.externalConversationId ?? conversation.customerRef ?? conversation.id,
    slaMinutes: conversation.slaMinutes ?? Math.max(1, Math.round((Date.now() - new Date(conversation.updatedAt).getTime()) / 60_000))
  };
}

function inferIntent(conversation: Conversation): string {
  if (conversation.status === "HANDOFF") return "HUMAN_REQUEST";
  if (conversation.status === "CLOSED") return "RESOLVED";
  return "UNKNOWN";
}

function inferRisk(conversation: Conversation): RiskLevel {
  if (conversation.status === "HANDOFF") return "MEDIUM";
  return "LOW";
}

function coerceCreditBalance(balance: CreditBalance): CreditBalance {
  return {
    ...balance,
    includedCredits: Number(balance.includedCredits),
    purchasedCredits: Number(balance.purchasedCredits),
    usedCredits: Number(balance.usedCredits),
    remainingCredits: Number(balance.remainingCredits)
  };
}

function coerceCreditLedger(ledger: CreditLedger): CreditLedger {
  return {
    ...ledger,
    reservedCredit: ledger.reservedCredit == null ? null : Number(ledger.reservedCredit),
    settledCredit: ledger.settledCredit == null ? null : Number(ledger.settledCredit)
  };
}

function mergeFeatureDescriptions(features: Array<Pick<FeatureFlag, "name" | "label" | "required" | "enabled">>): FeatureFlag[] {
  return features.map((feature) => {
    const local = defaultFeatureFlags.find((item) => item.name === feature.name);
    return {
      ...feature,
      description: local?.description ?? "Tenant feature gate"
    };
  });
}

function isUuid(value: string) {
  return /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(value);
}

function pageTitle(page: Page): string {
  return {
    dashboard: "운영 대시보드",
    tenant: "Tenant 연결",
    conversations: "상담 인박스",
    knowledge: "문서 관리",
    faq: "FAQ 후보 승인",
    approvals: "승인 요청",
    billing: "CS Credit",
    keys: "API Key / 채널",
    agent: "Agent 기능 설정",
    pii: "PII 정책",
    lab: "개발 API 테스트"
  }[page];
}

function senderLabel(sender: ConversationMessage["senderType"]) {
  return {
    CUSTOMER: "Customer",
    AI: "AI",
    HUMAN_AGENT: "Agent",
    ADMIN: "Admin"
  }[sender];
}

function hasRawPii(message: ConversationMessage) {
  const rawMessage = message.rawMessageEncrypted?.trim();
  if (!rawMessage) {
    return false;
  }
  return Boolean(message.hasPii || rawMessage !== message.maskedMessage.trim());
}

function formatTime(value: string) {
  return new Date(value).toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit" });
}

function formatRelative(value: string) {
  const minutes = Math.max(0, Math.round((Date.now() - new Date(value).getTime()) / 60_000));
  if (minutes < 60) return `${minutes}m ago`;
  return `${Math.round(minutes / 60)}h ago`;
}

function percentage(used: number, total: number) {
  return total > 0 ? Math.min(100, Math.round((used / total) * 100)) : 0;
}

function formatNumber(value: number) {
  return new Intl.NumberFormat("ko-KR").format(Math.round(value));
}

function cx(...classes: Array<string | false | null | undefined>) {
  return classes.filter(Boolean).join(" ");
}
