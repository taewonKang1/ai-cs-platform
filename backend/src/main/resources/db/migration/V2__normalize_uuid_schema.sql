-- Normalize internal identifiers to PostgreSQL UUID columns.
-- V1 already created many primary keys as UUID, but some internal reference
-- columns were left as VARCHAR and tenant_feature was missing.

ALTER TABLE tenant_credit_balance
  ALTER COLUMN tenant_id TYPE UUID USING NULLIF(tenant_id::text, '')::uuid;

ALTER TABLE credit_ledger
  ALTER COLUMN tenant_id TYPE UUID USING NULLIF(tenant_id::text, '')::uuid,
  ALTER COLUMN conversation_id TYPE UUID USING NULLIF(conversation_id::text, '')::uuid,
  ALTER COLUMN message_id TYPE UUID USING NULLIF(message_id::text, '')::uuid;

ALTER TABLE audit_log
  ALTER COLUMN tenant_id TYPE UUID USING NULLIF(tenant_id::text, '')::uuid;

ALTER TABLE approval_request
  ALTER COLUMN tenant_id TYPE UUID USING NULLIF(tenant_id::text, '')::uuid;

CREATE TABLE IF NOT EXISTS tenant_feature (
  id UUID PRIMARY KEY,
  tenant_id UUID NOT NULL,
  feature_name VARCHAR(255) NOT NULL,
  enabled BOOLEAN NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tenant_feature_tenant ON tenant_feature(tenant_id);
CREATE INDEX IF NOT EXISTS idx_tenant_feature_tenant_feature ON tenant_feature(tenant_id, feature_name);
