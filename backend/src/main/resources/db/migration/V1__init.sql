-- V1__init.sql

CREATE TABLE tenant (
  id UUID PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  business_type VARCHAR(100),
  plan VARCHAR(50) NOT NULL,
  status VARCHAR(30) NOT NULL,
  created_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL
);

CREATE TABLE tenant_setting (
  id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL,
  default_locale VARCHAR(10),
  timezone VARCHAR(50),
  raw_retention_days INTEGER,
  handoff_enabled BOOLEAN,
  auto_learning_enabled BOOLEAN,
  created_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL
);

CREATE TABLE tenant_api_key (
  id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL,
  api_key_hash VARCHAR(255) NOT NULL,
  status VARCHAR(30) NOT NULL,
  suspended_reason VARCHAR(100),
  created_at TIMESTAMP NOT NULL,
  suspended_at TIMESTAMP,
  revoked_at TIMESTAMP
);

CREATE TABLE conversation (
  id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL,
  channel VARCHAR(50) NOT NULL,
  external_conversation_id VARCHAR(255),
  customer_ref VARCHAR(255),
  status VARCHAR(50) NOT NULL,
  assigned_agent_id VARCHAR(255),
  created_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL
);

CREATE TABLE conversation_message (
  id UUID PRIMARY KEY,
  conversation_id UUID NOT NULL,
  sender_type VARCHAR(50) NOT NULL,
  raw_message_vault_ref VARCHAR(255),
  raw_message_encrypted TEXT,
  masked_message TEXT NOT NULL,
  has_pii BOOLEAN NOT NULL DEFAULT FALSE,
  pii_detected_count INTEGER NOT NULL DEFAULT 0,
  ai_generated BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMP NOT NULL
);

CREATE TABLE message_pii_entity (
  id UUID PRIMARY KEY,
  message_id UUID NOT NULL,
  entity_type VARCHAR(50) NOT NULL,
  token VARCHAR(100) NOT NULL,
  vault_ref VARCHAR(255),
  original_value_encrypted TEXT,
  confidence DECIMAL(5,4),
  detector VARCHAR(50),
  start_index INTEGER,
  end_index INTEGER,
  created_at TIMESTAMP NOT NULL
);

CREATE TABLE tenant_credit_balance (
  tenant_id VARCHAR(255) PRIMARY KEY,
  plan_id VARCHAR(50),
  included_credits DECIMAL(12,2) NOT NULL DEFAULT 0,
  purchased_credits DECIMAL(12,2) NOT NULL DEFAULT 0,
  used_credits DECIMAL(12,2) NOT NULL DEFAULT 0,
  remaining_credits DECIMAL(12,2) NOT NULL DEFAULT 0,
  billing_period_start DATE NOT NULL,
  billing_period_end DATE NOT NULL,
  status VARCHAR(30) NOT NULL,
  updated_at TIMESTAMP NOT NULL
);

CREATE TABLE credit_ledger (
  id UUID PRIMARY KEY,
  tenant_id VARCHAR(255) NOT NULL,
  conversation_id VARCHAR(255),
  message_id VARCHAR(255),
  event_type VARCHAR(100) NOT NULL,
  reserved_credit DECIMAL(10,2),
  settled_credit DECIMAL(10,2),
  status VARCHAR(30) NOT NULL,
  created_at TIMESTAMP NOT NULL
);

CREATE TABLE audit_log (
  id UUID PRIMARY KEY,
  tenant_id VARCHAR(255),
  actor_type VARCHAR(50) NOT NULL,
  actor_id VARCHAR(100),
  action VARCHAR(100) NOT NULL,
  resource_type VARCHAR(100),
  resource_id VARCHAR(100),
  reason VARCHAR(255),
  metadata TEXT,
  created_at TIMESTAMP NOT NULL
);

CREATE TABLE approval_request (
  id UUID PRIMARY KEY,
  tenant_id VARCHAR(255) NOT NULL,
  request_type VARCHAR(100) NOT NULL,
  requested_by_agent VARCHAR(100),
  proposed_action TEXT NOT NULL,
  reason VARCHAR(255),
  risk_level VARCHAR(30),
  status VARCHAR(30) NOT NULL,
  approved_by VARCHAR(100),
  created_at TIMESTAMP NOT NULL,
  resolved_at TIMESTAMP
);

CREATE INDEX idx_conversation_tenant ON conversation(tenant_id);
CREATE INDEX idx_message_conversation ON conversation_message(conversation_id);
CREATE INDEX idx_api_key_hash ON tenant_api_key(api_key_hash);
CREATE INDEX idx_audit_tenant ON audit_log(tenant_id);
CREATE INDEX idx_audit_resource ON audit_log(resource_id);
CREATE INDEX idx_approval_tenant ON approval_request(tenant_id);
CREATE INDEX idx_approval_status ON approval_request(status);