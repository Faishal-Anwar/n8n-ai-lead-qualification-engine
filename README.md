# AI Lead Qualification & CRM Sync Engine (Self-Hosted n8n + Docker + PostgreSQL)

A production-ready, client-owned B2B lead intake, deduplication, AI qualification, and tiered follow-up automation stack built with **self-hosted n8n**, **PostgreSQL 16**, **FastAPI**, and **Mailpit SMTP**—designed to replace costly Zapier/Make setups while eliminating duplicate CRM records and silent workflow failures.

![Cover](docs/portfolio_03_leadops_cover.png)

## Key Capabilities

1. **Strict Input Validation & Rejection Gate (`HTTP 400`)**
   - Normalizes incoming webhooks from Webflow, Typeform, Meta Lead Ads, or custom forms and cleanly rejects malformed/spam payloads before they consume AI tokens or pollute your CRM.
2. **Case-Insensitive PostgreSQL Deduplication Guard**
   - Prevents duplicate CRM contacts when the same prospect submits multiple forms or ads. Automatically merges touches (`touch_count`), updates `last_seen_at`, logs an immutable `lead_events` audit entry, and returns `{"deduplicated": true}`.
3. **AI ICP Qualification with Deterministic Schema Gate**
   - Connects to **OpenAI / Claude / OpenRouter / Groq** via `.env` (with an automatic zero-cost deterministic scorer fallback when running locally without an API key or if an upstream LLM times out).
   - Enforces bounded `icp_score` (`0–100`), normalized tier (`HOT ≥ 75`, `WARM 45–74`, `COLD < 45`), urgency, estimated deal value, and tailored outreach copy.
4. **Tiered Action Routing (`Switch` Node)**
   - **HOT (`≥ 75`):** Atomic PostgreSQL upsert → personalized AI follow-up email → instant Sales Alert (SMTP / Slack / Telegram) with a **15-minute SLA**.
   - **WARM (`45–74`):** Atomic PostgreSQL upsert → case-study email → automatic **48-hour follow-up** queued in `follow_ups`.
   - **COLD (`< 45`):** Quietly stored in CRM with `status = nurture` (zero noisy sales alerts).
5. **Dedicated Global Error Handler Workflow (`02_error_handler_alerting.json`)**
   - Captures any execution failure, logs workflow name, execution ID, failing node, and error payload into PostgreSQL `workflow_errors`, and dispatches an instant incident alert.

![Architecture & Live Proof](docs/portfolio_03_leadops_detail_en.png)

---

## Architecture

| Service | Container | Port | Purpose |
|---|---|---|---|
| **n8n** | `leadops-n8n` | `5680` | 19-node Lead Qualification workflow + Global Error Handler |
| **PostgreSQL 16** | `leadops-postgres` | `5433` | Relational CRM (`leads`, `lead_events`, `follow_ups`, `workflow_errors`) |
| **FastAPI Ops App** | `leadops-app` | `8090` | Live Lead Ops Console, webhook simulator, unified LLM/CRM/SMTP adapter |
| **Mailpit** | `leadops-mailpit` | `8026` / `1026` | Local SMTP capture inbox to verify rendered emails & alerts safely |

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

Run the automated 7-assertion end-to-end verification suite:

```bash
python3 tests/test_pipeline.py
```

Open the live interfaces:
- **Lead Ops Console:** `http://localhost:8090`
- **n8n Canvas:** `http://localhost:5680`
- **Mailpit Email Inbox:** `http://localhost:8026`

---

## Production Integration (.env)

Swap in real credentials inside `.env` without modifying any workflow node:
- **LLM:** Set `LLM_API_KEY`, `LLM_API_URL`, and `LLM_MODEL` (supports OpenAI, OpenRouter, Groq, or Anthropic proxy).
- **Email:** Point `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS` to Gmail Workspace, AWS SES, Postmark, or Resend.
- **Alerts & CRM Mirror:** Set `SLACK_WEBHOOK_URL`, `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID`, and `EXTERNAL_CRM_WEBHOOK_URL` (HubSpot, Airtable, GoHighLevel, or Google Sheets).
