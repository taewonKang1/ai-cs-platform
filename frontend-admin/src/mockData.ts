import type {
  ApprovalRequest,
  Conversation,
  ConversationMessage,
  CreditBalance,
  FaqCandidate,
  FeatureFlag,
  KnowledgeDocument,
  TenantApiKey
} from "./types";

const now = new Date("2026-05-13T10:30:00+09:00");

export const mockConversations: Conversation[] = [
  {
    id: "conv_delivery_001",
    tenantId: "mall_001",
    channel: "WEB_CHAT",
    customerRef: "anonymous_8271",
    status: "HANDOFF",
    assignedAgentId: "agent-yoon",
    createdAt: offset(-180),
    updatedAt: offset(-9),
    intent: "DELIVERY_DELAY",
    riskLevel: "HIGH",
    lastMessage: "배송이 5일째 안 오는데 보상 가능한가요?",
    slaMinutes: 9
  },
  {
    id: "conv_refund_002",
    tenantId: "mall_001",
    channel: "WEB_CHAT",
    customerRef: "cust_4482",
    status: "OPEN",
    createdAt: offset(-90),
    updatedAt: offset(-18),
    intent: "REFUND_POLICY",
    riskLevel: "MEDIUM",
    lastMessage: "주문번호 [ORDER_ID_1] 환불 가능한가요?",
    slaMinutes: 18
  },
  {
    id: "conv_product_003",
    tenantId: "mall_001",
    channel: "EMAIL",
    customerRef: "email_user",
    status: "AI_PROCESSING",
    createdAt: offset(-65),
    updatedAt: offset(-2),
    intent: "PRODUCT_QUESTION",
    riskLevel: "LOW",
    lastMessage: "사이즈 교환 기준을 알려주세요.",
    slaMinutes: 2
  },
  {
    id: "conv_privacy_004",
    tenantId: "mall_001",
    channel: "KAKAO",
    customerRef: "kakao_901",
    status: "CLOSED",
    createdAt: offset(-720),
    updatedAt: offset(-480),
    intent: "PRIVACY_ISSUE",
    riskLevel: "HIGH",
    lastMessage: "개인정보 원문은 상담원 권한으로만 확인했습니다.",
    slaMinutes: 0
  }
];

export const mockMessages: Record<string, ConversationMessage[]> = {
  conv_delivery_001: [
    message("m1", "conv_delivery_001", "CUSTOMER", "배송이 5일째 안 오는데 보상 가능한가요?", true, 1, offset(-32)),
    message(
      "m2",
      "conv_delivery_001",
      "AI",
      "배송 지연은 주문 상태 확인이 필요합니다. 상담원에게 현재 대화 요약을 전달하겠습니다.",
      false,
      0,
      offset(-31),
      true
    ),
    message(
      "m3",
      "conv_delivery_001",
      "ADMIN",
      "Handoff summary: 배송 지연 5일 이상, 보상 기대 문맥, 우선순위 HIGH.",
      false,
      0,
      offset(-28)
    )
  ],
  conv_refund_002: [
    message("m4", "conv_refund_002", "CUSTOMER", "주문번호 [ORDER_ID_1] 환불 가능한가요?", true, 1, offset(-20)),
    message(
      "m5",
      "conv_refund_002",
      "AI",
      "환불은 상품 수령 후 7일 이내이며 미사용 상태인 경우 가능합니다. 주문 상태 확인은 상담원이 이어서 안내할 수 있습니다.",
      false,
      0,
      offset(-19),
      true
    )
  ],
  conv_product_003: [
    message("m6", "conv_product_003", "CUSTOMER", "사이즈 교환 기준을 알려주세요.", false, 0, offset(-4)),
    message(
      "m7",
      "conv_product_003",
      "AI",
      "교환은 수령 후 7일 이내, 택 제거 전 상품에 한해 접수할 수 있습니다.",
      false,
      0,
      offset(-3),
      true
    )
  ],
  conv_privacy_004: [
    message("m8", "conv_privacy_004", "CUSTOMER", "[PHONE_1]로 연락주세요.", true, 1, offset(-650)),
    message("m9", "conv_privacy_004", "AI", "연락처 확인이 필요한 요청은 상담원에게 연결하겠습니다.", false, 0, offset(-649), true)
  ]
};

export const mockCreditBalance: CreditBalance = {
  tenantId: "mall_001",
  planId: "STARTER",
  includedCredits: 10000,
  purchasedCredits: 2000,
  usedCredits: 8460,
  remainingCredits: 3540,
  billingPeriodStart: "2026-05-01",
  billingPeriodEnd: "2026-05-31",
  status: "WARNING",
  updatedAt: offset(-12)
};

export const mockApiKeys: TenantApiKey[] = [
  {
    id: "key_widget_live",
    tenantId: "mall_001",
    apiKeyHash: "sha256:7b6d4c...a91e",
    status: "ACTIVE",
    createdAt: offset(-1440)
  },
  {
    id: "key_server_ops",
    tenantId: "mall_001",
    apiKeyHash: "sha256:31ee9b...10af",
    status: "WARNING",
    suspendedReason: null,
    createdAt: offset(-4320)
  }
];

export const mockKnowledgeDocuments: KnowledgeDocument[] = [
  {
    id: "doc_refund_v12",
    title: "환불 정책",
    docType: "환불 정책",
    visibility: "customer_public",
    version: "v12",
    status: "READY",
    chunkCount: 18,
    updatedAt: offset(-260)
  },
  {
    id: "doc_delivery_v7",
    title: "배송 지연/보상 정책",
    docType: "배송 정책",
    visibility: "customer_public",
    version: "v7",
    status: "APPROVED",
    chunkCount: 11,
    updatedAt: offset(-1440)
  },
  {
    id: "doc_exchange_draft",
    title: "교환 정책 개정안",
    docType: "교환 정책",
    visibility: "internal_only",
    version: "draft",
    status: "DRAFT",
    chunkCount: 0,
    updatedAt: offset(-40)
  }
];

export const mockFaqCandidates: FaqCandidate[] = [
  {
    id: "faq_gap_001",
    question: "배송이 약속일보다 3일 이상 늦으면 보상이 있나요?",
    answer: "배송 지연 보상은 고객사 정책과 실제 주문 상태 확인 후 안내됩니다. 자동 지급은 하지 않고 상담원이 최종 확인합니다.",
    repeatCount: 24,
    sourceIntent: "DELIVERY_DELAY",
    riskLevel: "MEDIUM",
    status: "PENDING"
  },
  {
    id: "faq_gap_002",
    question: "쿠폰을 사용한 주문도 부분 환불이 가능한가요?",
    answer: "쿠폰 적용 주문의 부분 환불은 결제수단과 쿠폰 조건에 따라 달라질 수 있어 상담원 확인이 필요합니다.",
    repeatCount: 17,
    sourceIntent: "REFUND_POLICY",
    riskLevel: "LOW",
    status: "PENDING"
  }
];

export const mockApprovals: ApprovalRequest[] = [
  {
    id: "apr_1001",
    requestType: "FAQ_PUBLISH",
    requestedByAgent: "KNOWLEDGE_GAP_AGENT",
    proposedAction: "배송 지연 보상 FAQ를 customer_public 지식으로 반영",
    reason: "최근 7일 동일 질문 24건 발생",
    riskLevel: "MEDIUM",
    status: "PENDING",
    createdAt: offset(-21)
  },
  {
    id: "apr_1002",
    requestType: "COUPON_ISSUE",
    requestedByAgent: "COMPENSATION_POLICY_AGENT",
    proposedAction: "배송 지연 고객에게 3,000 포인트 지급 후보 생성",
    reason: "정책상 배송 지연 5일 이상",
    riskLevel: "HIGH",
    status: "PENDING",
    createdAt: offset(-11)
  }
];

export const defaultFeatureFlags: FeatureFlag[] = [
  {
    name: "PII_SHIELD",
    label: "PII Shield",
    description: "Agent/LLM 호출 전 개인정보 탐지와 마스킹을 강제합니다.",
    enabled: true,
    required: true
  },
  {
    name: "TRIAGE",
    label: "Basic Triage",
    description: "Intent, risk, priority를 먼저 분류합니다.",
    enabled: true,
    required: true
  },
  {
    name: "RAG_ANSWER",
    label: "RAG Answer",
    description: "승인된 FAQ/정책 문서 기반 답변을 생성합니다.",
    enabled: true,
    required: false
  },
  {
    name: "HANDOFF_SUMMARY",
    label: "Handoff Summary",
    description: "상담원 전환 시 이전 대화를 요약합니다.",
    enabled: true,
    required: true
  },
  {
    name: "COMPENSATION_AGENT",
    label: "Compensation Agent",
    description: "보상 가능성만 추천하고 지급은 approval로 넘깁니다.",
    enabled: false,
    required: false
  },
  {
    name: "KNOWLEDGE_GROWTH",
    label: "Knowledge Growth",
    description: "답변 실패와 반복 질문을 FAQ 후보로 묶습니다.",
    enabled: true,
    required: false
  },
  {
    name: "AUTO_LEARNING",
    label: "Auto Learning Candidate",
    description: "자동 학습 후보를 만들되 공개 반영은 승인 후에만 합니다.",
    enabled: false,
    required: false
  }
];

function offset(minutes: number): string {
  return new Date(now.getTime() + minutes * 60_000).toISOString();
}

function message(
  id: string,
  conversationId: string,
  senderType: ConversationMessage["senderType"],
  maskedMessage: string,
  hasPii: boolean,
  piiDetectedCount: number,
  createdAt: string,
  aiGenerated = false
): ConversationMessage {
  return {
    id,
    conversationId,
    senderType,
    maskedMessage,
    hasPii,
    piiDetectedCount,
    aiGenerated,
    createdAt
  };
}
