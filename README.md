# AI Lead Qualification & CRM Sync Engine

![Self-Hosted n8n](https://img.shields.io/badge/n8n-Self--Hosted%20Docker-ea4b71?style=flat-square&logo=n8n&logoColor=white)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169e1?style=flat-square&logo=postgresql&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Python%203.12-009688?style=flat-square&logo=fastapi&logoColor=white)
![E2E Verified](https://img.shields.io/badge/E2E%20Tests-7%2F7%20Passing-10b981?style=flat-square)
![License: MIT](https://img.shields.io/badge/License-MIT-38bdf8?style=flat-square)

A production-ready, client-owned B2B lead intake, deduplication, AI qualification, and tiered follow-up automation stack built with **self-hosted n8n**, **PostgreSQL 16**, **FastAPI**, and **Mailpit SMTP**—designed to replace costly Zapier/Make plans while eliminating duplicate CRM contacts and silent workflow failures.

![Cover](docs/portfolio_03_leadops_cover.png)

---

## Business Problem Solved
- **Duplicate CRM contacts** from prospects submitting across Webflow forms, Typeform, LinkedIn, and Meta Lead Ads.
- **Slow response to high-intent buyers** because sales teams cannot distinguish `$10K+` urgent inquiries from low-intent freemail submissions.
- **High recurring SaaS bills** (`$150–$500/mo` on Zapier/Make) replaced by a single self-hosted Docker Compose stack (`~$6/mo` VPS).
- **Silent automation failures** solved with a dedicated global n8n Error Trigger workflow and PostgreSQL incident log.

## Key Engineering Features
1. **Strict Input Sanitization & Rejection Gate (`HTTP 400`):** Rejects malformed/missing-email payloads before consuming LLM tokens or touching the database.
2. **Case-Insensitive PostgreSQL Deduplication Guard:** Prevents duplicate CRM records; merges repeat submissions, increments `touch_count`, and logs an immutable `lead_events` audit entry.
3. **AI ICP Qualification + Deterministic Schema Gate:** Integrates with **OpenAI / Claude / OpenRouter / Groq** via `.env` (with an automatic zero-cost deterministic scorer fallback for local demos or LLM outages). Enforces bounded `icp_score` (`0–100`) and strict tiers (`HOT ≥ 75`, `WARM 45–74`, `COLD < 45`).
4. **Tiered Action Routing (`Switch` Node):**
   - **HOT (`≥ 75`):** Atomic PostgreSQL upsert → personalized AI follow-up email → instant Sales Alert (SMTP / Slack / Telegram) with a **15-minute SLA**.
   - **WARM (`45–74`):** Atomic PostgreSQL upsert → case-study email → automatic **48-hour follow-up** queued in `follow_ups`.
   - **COLD (`< 45`):** Quietly stored in CRM (`status = nurture`) with zero noisy sales alerts.
5. **Global Error Handler (`02_error_handler_alerting.json`):** Catches unhandled node errors, writes execution context to `workflow_errors`, and dispatches an instant incident alert.

![Architecture & Live Proof](docs/portfolio_03_leadops_detail_en.png)

---

## Architecture

| Service | Container | Local Port | Responsibility |
|---|---|---|---|
| **n8n** | `leadops-n8n` | `5680` | 19-node Lead Qualification workflow + Global Error Handler |
| **PostgreSQL 16** | `leadops-postgres` | `5433` | Relational CRM (`leads`, `lead_events`, `follow_ups`, `workflow_errors`) |
| **FastAPI Ops App** | `leadops-app` | `8090` | Live Lead Ops Console, webhook simulator, unified LLM/CRM/SMTP adapter |
| **Mailpit** | `leadops-mailpit` | `8026` / `1026` | Local SMTP capture inbox to inspect rendered emails & alerts safely |

---

## Quick Start (One-Command Local Stack)

```bash
cp .env.example .env
python3 tools/build_workflows.py
docker compose up -d --build
```

Import and publish both workflows into n8n:

```bash
docker exec leadops-n8n n8n import:workflow --input=/workflows/02_error_handler_alerting.json
docker exec leadops-n8n n8n import:workflow --input=/workflows/01_ai_lead_intake_qualification.json
docker exec leadops-n8n n8n publish:workflow --id=leadops-error-handler-v1
docker exec leadops-n8n n8n publish:workflow --id=leadops-main-pipeline-v1
docker restart leadops-n8n
```

Run the automated 7-assertion end-to-end test suite:

```bash
python3 tests/test_pipeline.py
```

Open live interfaces:
- **Lead Ops Console:** `http://localhost:8090`
- **n8n Canvas:** `http://localhost:5680`
- **Mailpit Email Inbox:** `http://localhost:8026`

---

## Sample Webhook Contract

### Request (`POST /webhook/lead-intake`)
```json
{
  "full_name": "Elena Rostova",
  "email": "elena.rostova@apexlogistics.io",
  "company": "Apex Logistics",
  "role_title": "VP of Operations",
  "budget_range": "$8,000 - $12,000",
  "team_size": "50+ employees",
  "source": "webflow_demo_form",
  "message": "We are losing leads daily and paying $650/mo on Zapier. Need to migrate to self-hosted n8n ASAP."
}
```

### Response (`200 OK`)
```json
{
  "status": "processed",
  "deduplicated": false,
  "lead_id": 1,
  "tier": "HOT",
  "icp_score": 95,
  "estimated_deal_value": 12000,
  "actions": [
    "crm_upserted",
    "personalized_email_sent",
    "sales_hot_alert_dispatched"
  ]
}
```

---

## Production Deployment & Client Handover Checklist
- [ ] Deploy on client-owned VPS with HTTPS reverse proxy (Caddy/Nginx/Cloudflare) and Webhook Header Auth.
- [ ] Paste client-owned `LLM_API_KEY`, `SMTP_*` (Gmail Workspace / Resend / AWS SES), `SLACK_WEBHOOK_URL`, or `TELEGRAM_BOT_TOKEN` into `.env`.
- [ ] Optional: Set `EXTERNAL_CRM_WEBHOOK_URL` or swap the Stage 3 upsert node with native n8n **HubSpot / GoHighLevel / Airtable / Google Sheets** nodes.
- [ ] Zero hardcoded secrets—all code, workflows, and credentials stay 100% under client ownership.
