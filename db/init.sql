-- =============================================================================
-- AI Lead Qualification & CRM Automation Engine — PostgreSQL Schema
-- =============================================================================

CREATE TABLE IF NOT EXISTS leads (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(255) NOT NULL,
    company VARCHAR(255),
    company_domain VARCHAR(255),
    role_title VARCHAR(255),
    phone VARCHAR(64),
    source VARCHAR(100) NOT NULL DEFAULT 'web_form',
    budget_range VARCHAR(100),
    team_size VARCHAR(64),
    message TEXT,
    is_corporate_email BOOLEAN NOT NULL DEFAULT FALSE,
    icp_score INTEGER NOT NULL DEFAULT 0 CHECK (icp_score >= 0 AND icp_score <= 100),
    tier VARCHAR(16) NOT NULL DEFAULT 'COLD' CHECK (tier IN ('HOT', 'WARM', 'COLD')),
    urgency VARCHAR(16) NOT NULL DEFAULT 'LOW',
    estimated_deal_value INTEGER NOT NULL DEFAULT 0,
    ai_summary TEXT,
    recommended_angle TEXT,
    scoring_mode VARCHAR(32) NOT NULL DEFAULT 'deterministic_fallback',
    status VARCHAR(32) NOT NULL DEFAULT 'new',
    touch_count INTEGER NOT NULL DEFAULT 1,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_leads_tier ON leads (tier);
CREATE INDEX IF NOT EXISTS idx_leads_domain ON leads (company_domain);
CREATE INDEX IF NOT EXISTS idx_leads_last_seen ON leads (last_seen_at DESC);

CREATE TABLE IF NOT EXISTS lead_events (
    id SERIAL PRIMARY KEY,
    lead_id INTEGER REFERENCES leads(id) ON DELETE CASCADE,
    event_type VARCHAR(64) NOT NULL,
    channel VARCHAR(64) NOT NULL DEFAULT 'n8n',
    deduplicated BOOLEAN NOT NULL DEFAULT FALSE,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_lead_events_lead_id ON lead_events (lead_id);
CREATE INDEX IF NOT EXISTS idx_lead_events_created ON lead_events (created_at DESC);

CREATE TABLE IF NOT EXISTS follow_ups (
    id SERIAL PRIMARY KEY,
    lead_id INTEGER NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    tier VARCHAR(16) NOT NULL,
    action_type VARCHAR(64) NOT NULL,
    subject VARCHAR(255),
    body TEXT,
    sla_minutes INTEGER,
    status VARCHAR(32) NOT NULL DEFAULT 'sent',
    scheduled_for TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS workflow_errors (
    id SERIAL PRIMARY KEY,
    workflow_name VARCHAR(255) NOT NULL,
    execution_id VARCHAR(128),
    failed_node VARCHAR(255),
    error_message TEXT NOT NULL,
    raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    alert_sent BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
