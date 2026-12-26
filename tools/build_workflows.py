#!/usr/bin/env python3
"""
Programmatic n8n Workflow Builder for the AI Lead Qualification & CRM Automation Engine.
Generates two production-ready, cleanly laid-out n8n workflow JSON files:
  1. workflows/01_ai_lead_intake_qualification.json  (19 nodes + 4 stage sticky notes)
  2. workflows/02_error_handler_alerting.json        (4 nodes + 1 sticky note)
"""

import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "workflows"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def sticky(uid: str, name: str, content: str, x: int, y: int, w: int, h: int, color: int):
    return {
        "parameters": {"content": content, "height": h, "width": w, "color": color},
        "id": uid,
        "name": name,
        "type": "n8n-nodes-base.stickyNote",
        "typeVersion": 1,
        "position": [x, y],
    }


def code_node(uid: str, name: str, js_code: str, x: int, y: int):
    return {
        "parameters": {"jsCode": js_code},
        "id": uid,
        "name": name,
        "type": "n8n-nodes-base.code",
        "typeVersion": 2,
        "position": [x, y],
    }


def http_post(uid: str, name: str, url: str, body_expr: str, x: int, y: int):
    return {
        "parameters": {
            "method": "POST",
            "url": url,
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": body_expr,
            "options": {"timeout": 25000},
        },
        "id": uid,
        "name": name,
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": [x, y],
    }


def build_error_workflow():
    nodes = [
        sticky(
            "err-sticky-1",
            "Stage: Global Error Handler",
            "## Dedicated Error Handler & Alerting\nCatches any unhandled exception across lead workflows, logs structured context to PostgreSQL, and dispatches instant SMTP / Slack / Telegram incident alerts.",
            160,
            120,
            920,
            340,
            3,
        ),
        {
            "parameters": {},
            "id": "err-trigger",
            "name": "Error Trigger",
            "type": "n8n-nodes-base.errorTrigger",
            "typeVersion": 1,
            "position": [220, 280],
        },
        code_node(
            "err-format",
            "Format Incident Payload",
            """const data = $input.first().json || {};
const wf = data.workflow || {};
const exec = data.execution || {};
const err = exec.error || {};
return [{
  json: {
    workflow_name: wf.name || 'AI Lead Qualification Engine',
    execution_id: String(exec.id || 'unknown'),
    failed_node: exec.lastNodeExecuted || 'Unknown Node',
    error_message: err.message || 'Unhandled workflow error',
    timestamp: new Date().toISOString()
  }
}];""",
            480,
            280,
        ),
        http_post(
            "err-log-alert",
            "Log Error & Dispatch Alert",
            "http://ops-app:8090/internal/log-error",
            "={{ JSON.stringify($json) }}",
            760,
            280,
        ),
    ]

    connections = {
        "Error Trigger": {"main": [[{"node": "Format Incident Payload", "type": "main", "index": 0}]]},
        "Format Incident Payload": {"main": [[{"node": "Log Error & Dispatch Alert", "type": "main", "index": 0}]]},
    }

    return {
        "id": "leadops-error-handler-v1",
        "name": "02 — Global Error Handler & Incident Alerting",
        "nodes": nodes,
        "connections": connections,
        "active": False,
        "settings": {"executionOrder": "v1"},
        "tags": [],
    }


def build_main_workflow():
    sanitize_js = r"""const raw = $input.first().json || {};
const body = (raw.body && typeof raw.body === 'object') ? raw.body : raw;

const email = String(body.email || '').trim().toLowerCase();
const fullName = String(body.full_name || body.name || '').trim();
const company = String(body.company || '').trim();
const roleTitle = String(body.role_title || body.role || '').trim();
const phone = String(body.phone || '').trim();
const source = String(body.source || 'web_form').trim().toLowerCase();
const budgetRange = String(body.budget_range || body.budget || '').trim();
const teamSize = String(body.team_size || '').trim();
const message = String(body.message || '').trim();

const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const isValid = emailRegex.test(email) && fullName.length >= 2;
const domain = isValid ? email.split('@')[1] : '';
const freemail = ['gmail.com','yahoo.com','hotmail.com','outlook.com','icloud.com','proton.me','protonmail.com'];

return [{
  json: {
    valid: isValid,
    validation_error: isValid ? null : 'Missing or invalid email / full_name',
    received_at: new Date().toISOString(),
    lead: {
      email,
      full_name: fullName,
      company,
      company_domain: domain,
      is_corporate_email: isValid && !freemail.includes(domain),
      role_title: roleTitle,
      phone,
      source,
      budget_range: budgetRange,
      team_size: teamSize,
      message
    }
  }
}];"""

    schema_gate_js = r"""const lead = $('Sanitize & Validate Schema').first().json.lead;
const ai = $input.first().json || {};

let score = Number(ai.icp_score);
if (!Number.isFinite(score)) score = 25;
score = Math.max(0, Math.min(100, Math.round(score)));

const tier = score >= 75 ? 'HOT' : (score >= 45 ? 'WARM' : 'COLD');
const urgency = ['HIGH', 'MEDIUM', 'LOW'].includes(String(ai.urgency || '').toUpperCase())
  ? String(ai.urgency).toUpperCase()
  : (tier === 'HOT' ? 'HIGH' : 'MEDIUM');

return [{
  json: {
    ...lead,
    icp_score: score,
    tier,
    urgency,
    estimated_deal_value: Math.max(0, Math.round(Number(ai.estimated_deal_value) || 0)),
    ai_summary: String(ai.ai_summary || `${tier} lead (${score}/100)`).slice(0, 400),
    recommended_angle: String(ai.recommended_angle || '').slice(0, 400),
    personalized_subject: String(ai.personalized_subject || `Following up on your inquiry`).slice(0, 200),
    personalized_email_body: String(ai.personalized_email_body || '').slice(0, 2000),
    scoring_mode: String(ai.scoring_mode || 'deterministic_fallback')
  }
}];"""

    merge_crm_js = r"""const qualified = $('Deterministic Schema Gate').first().json;
const crm = $input.first().json || {};
const saved = crm.lead || {};
return [{
  json: {
    ...qualified,
    lead_id: saved.id,
    status: saved.status,
    touch_count: saved.touch_count || 1,
    external_crm_mirrored: Boolean(crm.external_crm_mirrored)
  }
}];"""

    nodes = [
        # --- Sticky Notes (4 Clean Stages) ---
        sticky(
            "st-1",
            "Stage 1: Intake & Dedup",
            "## 1. Intake, Validation & Dedup Guard\nWebhook trigger → strict email/field validation → PostgreSQL idempotency check prevents duplicate CRM contacts across forms & ads.",
            120,
            80,
            1060,
            560,
            5,
        ),
        sticky(
            "st-2",
            "Stage 2: AI Qualification",
            "## 2. AI Qualification & Deterministic Gate\nScores ICP fit (0–100), extracts urgency & deal value, drafts personalized outreach, then validates strict JSON schema & score thresholds.",
            1220,
            80,
            820,
            560,
            4,
        ),
        sticky(
            "st-3",
            "Stage 3: CRM & Routing",
            "## 3. PostgreSQL CRM Upsert & Tier Router\nAtomic upsert into PostgreSQL CRM (+ optional HubSpot/Sheets mirror), then routes leads into HOT (≥75), WARM (45–74), or COLD (<45) tracks.",
            2080,
            80,
            620,
            560,
            6,
        ),
        sticky(
            "st-4",
            "Stage 4: Actions & Response",
            "## 4. Tiered Actions, Alerts & JSON Response\nHOT: instant email + Slack/Telegram/SMTP alert (15m SLA). WARM: value email + 48h follow-up. COLD: quiet nurture log. Returns structured HTTP JSON.",
            2740,
            80,
            900,
            560,
            2,
        ),
        # --- Stage 1 Nodes ---
        {
            "parameters": {
                "httpMethod": "POST",
                "path": "lead-intake",
                "responseMode": "responseNode",
                "options": {},
            },
            "id": "n-webhook",
            "name": "Webhook: Lead Intake",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 2,
            "webhookId": "lead-intake-v1",
            "position": [180, 300],
        },
        code_node("n-sanitize", "Sanitize & Validate Schema", sanitize_js, 420, 300),
        {
            "parameters": {
                "conditions": {
                    "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
                    "conditions": [
                        {
                            "id": "cond-valid",
                            "leftValue": "={{ $json.valid }}",
                            "rightValue": True,
                            "operator": {"type": "boolean", "operation": "equals"},
                        }
                    ],
                    "combinator": "and",
                },
                "options": {},
            },
            "id": "n-if-valid",
            "name": "Valid Payload?",
            "type": "n8n-nodes-base.if",
            "typeVersion": 2,
            "position": [660, 300],
        },
        {
            "parameters": {
                "respondWith": "json",
                "responseBody": "={{ JSON.stringify({ status: 'rejected', error: $json.validation_error }) }}",
                "options": {"responseCode": 400},
            },
            "id": "n-resp-400",
            "name": "Respond 400 Invalid",
            "type": "n8n-nodes-base.respondToWebhook",
            "typeVersion": 1.1,
            "position": [920, 480],
        },
        http_post(
            "n-dedup",
            "PostgreSQL Dedup Check",
            "http://ops-app:8090/internal/dedup-check",
            "={{ JSON.stringify({ email: $json.lead.email, company_domain: $json.lead.company_domain, source: $json.lead.source, message: $json.lead.message }) }}",
            920,
            240,
        ),
        {
            "parameters": {
                "conditions": {
                    "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
                    "conditions": [
                        {
                            "id": "cond-dup",
                            "leftValue": "={{ $json.is_duplicate }}",
                            "rightValue": True,
                            "operator": {"type": "boolean", "operation": "equals"},
                        }
                    ],
                    "combinator": "and",
                },
                "options": {},
            },
            "id": "n-if-dup",
            "name": "Duplicate Lead?",
            "type": "n8n-nodes-base.if",
            "typeVersion": 2,
            "position": [1260, 240],
        },
        {
            "parameters": {
                "respondWith": "json",
                "responseBody": "={{ JSON.stringify({ status: 'deduplicated', deduplicated: true, lead_id: $json.existing_lead.id, tier: $json.existing_lead.tier, icp_score: $json.existing_lead.icp_score, touch_count: $json.existing_lead.touch_count, message: 'Existing CRM contact updated; duplicate creation prevented.' }) }}",
                "options": {"responseCode": 200},
            },
            "id": "n-resp-dup",
            "name": "Respond 200 Deduplicated",
            "type": "n8n-nodes-base.respondToWebhook",
            "typeVersion": 1.1,
            "position": [1540, 460],
        },
        # --- Stage 2 Nodes ---
        http_post(
            "n-ai-qualify",
            "AI Lead Qualification",
            "http://ops-app:8090/internal/ai-qualify",
            "={{ JSON.stringify($('Sanitize & Validate Schema').first().json.lead) }}",
            1540,
            220,
        ),
        code_node("n-schema-gate", "Deterministic Schema Gate", schema_gate_js, 1800, 220),
        # --- Stage 3 Nodes ---
        http_post(
            "n-crm-upsert",
            "Upsert PostgreSQL CRM",
            "http://ops-app:8090/internal/crm-upsert",
            "={{ JSON.stringify($json) }}",
            2120,
            220,
        ),
        code_node("n-merge-crm", "Attach CRM Lead ID", merge_crm_js, 2340, 220),
        {
            "parameters": {
                "rules": {
                    "values": [
                        {
                            "conditions": {
                                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
                                "conditions": [
                                    {
                                        "id": "r-hot",
                                        "leftValue": "={{ $json.tier }}",
                                        "rightValue": "HOT",
                                        "operator": {"type": "string", "operation": "equals"},
                                    }
                                ],
                                "combinator": "and",
                            },
                            "renameOutput": True,
                            "outputKey": "HOT",
                        },
                        {
                            "conditions": {
                                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
                                "conditions": [
                                    {
                                        "id": "r-warm",
                                        "leftValue": "={{ $json.tier }}",
                                        "rightValue": "WARM",
                                        "operator": {"type": "string", "operation": "equals"},
                                    }
                                ],
                                "combinator": "and",
                            },
                            "renameOutput": True,
                            "outputKey": "WARM",
                        },
                    ]
                },
                "options": {"fallbackOutput": "extra"},
            },
            "id": "n-tier-switch",
            "name": "Route by ICP Tier",
            "type": "n8n-nodes-base.switch",
            "typeVersion": 3.2,
            "position": [2540, 220],
        },
        # --- Stage 4 Nodes: HOT Branch ---
        http_post(
            "n-hot-email",
            "HOT: Send Personalized Email",
            "http://ops-app:8090/internal/send-email",
            "={{ JSON.stringify({ lead_id: $json.lead_id, to_email: $json.email, subject: $json.personalized_subject, body: $json.personalized_email_body, tier: 'HOT', sla_minutes: 15 }) }}",
            2820,
            160,
        ),
        http_post(
            "n-hot-alert",
            "HOT: Instant Sales Alert",
            "http://ops-app:8090/internal/send-alert",
            "={{ JSON.stringify($('Attach CRM Lead ID').first().json) }}",
            3080,
            160,
        ),
        {
            "parameters": {
                "respondWith": "json",
                "responseBody": "={{ JSON.stringify({ status: 'processed', deduplicated: false, lead_id: $('Attach CRM Lead ID').first().json.lead_id, tier: 'HOT', icp_score: $('Attach CRM Lead ID').first().json.icp_score, estimated_deal_value: $('Attach CRM Lead ID').first().json.estimated_deal_value, actions: ['crm_upserted', 'personalized_email_sent', 'sales_hot_alert_dispatched'] }) }}",
                "options": {"responseCode": 200},
            },
            "id": "n-resp-hot",
            "name": "Respond 200 HOT",
            "type": "n8n-nodes-base.respondToWebhook",
            "typeVersion": 1.1,
            "position": [3360, 160],
        },
        # --- Stage 4 Nodes: WARM Branch ---
        http_post(
            "n-warm-email",
            "WARM: Send Case-Study Email",
            "http://ops-app:8090/internal/send-email",
            "={{ JSON.stringify({ lead_id: $json.lead_id, to_email: $json.email, subject: $json.personalized_subject, body: $json.personalized_email_body, tier: 'WARM', sla_minutes: 120 }) }}",
            2820,
            340,
        ),
        http_post(
            "n-warm-schedule",
            "WARM: Queue 48h Follow-Up",
            "http://ops-app:8090/internal/schedule-followup",
            "={{ JSON.stringify({ lead_id: $('Attach CRM Lead ID').first().json.lead_id, tier: 'WARM', delay_hours: 48, subject: '48h check-in: ' + $('Attach CRM Lead ID').first().json.company }) }}",
            3080,
            340,
        ),
        {
            "parameters": {
                "respondWith": "json",
                "responseBody": "={{ JSON.stringify({ status: 'processed', deduplicated: false, lead_id: $('Attach CRM Lead ID').first().json.lead_id, tier: 'WARM', icp_score: $('Attach CRM Lead ID').first().json.icp_score, estimated_deal_value: $('Attach CRM Lead ID').first().json.estimated_deal_value, actions: ['crm_upserted', 'case_study_email_sent', 'followup_48h_queued'] }) }}",
                "options": {"responseCode": 200},
            },
            "id": "n-resp-warm",
            "name": "Respond 200 WARM",
            "type": "n8n-nodes-base.respondToWebhook",
            "typeVersion": 1.1,
            "position": [3360, 340],
        },
        # --- Stage 4 Nodes: COLD Branch ---
        {
            "parameters": {
                "respondWith": "json",
                "responseBody": "={{ JSON.stringify({ status: 'processed', deduplicated: false, lead_id: $json.lead_id, tier: 'COLD', icp_score: $json.icp_score, estimated_deal_value: $json.estimated_deal_value, actions: ['crm_nurture_logged'] }) }}",
                "options": {"responseCode": 200},
            },
            "id": "n-resp-cold",
            "name": "Respond 200 COLD",
            "type": "n8n-nodes-base.respondToWebhook",
            "typeVersion": 1.1,
            "position": [2820, 500],
        },
    ]

    connections = {
        "Webhook: Lead Intake": {"main": [[{"node": "Sanitize & Validate Schema", "type": "main", "index": 0}]]},
        "Sanitize & Validate Schema": {"main": [[{"node": "Valid Payload?", "type": "main", "index": 0}]]},
        "Valid Payload?": {
            "main": [
                [{"node": "PostgreSQL Dedup Check", "type": "main", "index": 0}],
                [{"node": "Respond 400 Invalid", "type": "main", "index": 0}],
            ]
        },
        "PostgreSQL Dedup Check": {"main": [[{"node": "Duplicate Lead?", "type": "main", "index": 0}]]},
        "Duplicate Lead?": {
            "main": [
                [{"node": "Respond 200 Deduplicated", "type": "main", "index": 0}],
                [{"node": "AI Lead Qualification", "type": "main", "index": 0}],
            ]
        },
        "AI Lead Qualification": {"main": [[{"node": "Deterministic Schema Gate", "type": "main", "index": 0}]]},
        "Deterministic Schema Gate": {"main": [[{"node": "Upsert PostgreSQL CRM", "type": "main", "index": 0}]]},
        "Upsert PostgreSQL CRM": {"main": [[{"node": "Attach CRM Lead ID", "type": "main", "index": 0}]]},
        "Attach CRM Lead ID": {"main": [[{"node": "Route by ICP Tier", "type": "main", "index": 0}]]},
        "Route by ICP Tier": {
            "main": [
                [{"node": "HOT: Send Personalized Email", "type": "main", "index": 0}],
                [{"node": "WARM: Send Case-Study Email", "type": "main", "index": 0}],
                [{"node": "Respond 200 COLD", "type": "main", "index": 0}],
            ]
        },
        "HOT: Send Personalized Email": {"main": [[{"node": "HOT: Instant Sales Alert", "type": "main", "index": 0}]]},
        "HOT: Instant Sales Alert": {"main": [[{"node": "Respond 200 HOT", "type": "main", "index": 0}]]},
        "WARM: Send Case-Study Email": {"main": [[{"node": "WARM: Queue 48h Follow-Up", "type": "main", "index": 0}]]},
        "WARM: Queue 48h Follow-Up": {"main": [[{"node": "Respond 200 WARM", "type": "main", "index": 0}]]},
    }

    return {
        "id": "leadops-main-pipeline-v1",
        "name": "01 — AI Lead Intake, Qualification & CRM Sync",
        "nodes": nodes,
        "connections": connections,
        "active": False,
        "settings": {
            "executionOrder": "v1",
            "errorWorkflow": "leadops-error-handler-v1",
        },
        "tags": [],
    }


def main():
    wf1 = build_main_workflow()
    wf2 = build_error_workflow()
    p1 = OUT_DIR / "01_ai_lead_intake_qualification.json"
    p2 = OUT_DIR / "02_error_handler_alerting.json"
    p1.write_text(json.dumps(wf1, indent=2), encoding="utf-8")
    p2.write_text(json.dumps(wf2, indent=2), encoding="utf-8")
    print(f"Generated {p1} ({len(wf1['nodes'])} nodes including sticky notes)")
    print(f"Generated {p2} ({len(wf2['nodes'])} nodes including sticky notes)")


if __name__ == "__main__":
    main()
