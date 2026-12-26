import json
import os
import re
import smtplib
import time
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Optional

import httpx
import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from psycopg.rows import dict_row
from pydantic import BaseModel

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://lead_ops_user:lead_ops_secure_pass@postgres:5432/lead_ops",
)
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "http://n8n:5678/webhook/lead-intake")

LLM_API_URL = os.getenv("LLM_API_URL", "https://api.openai.com/v1/chat/completions")
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "20"))

SMTP_HOST = os.getenv("SMTP_HOST", "mailpit")
SMTP_PORT = int(os.getenv("SMTP_PORT", "1025"))
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASS = os.getenv("SMTP_PASS", "").strip()
SMTP_FROM = os.getenv("SMTP_FROM", "automation@faishal-leadops.local")
ALERT_RECIPIENT_EMAIL = os.getenv(
    "ALERT_RECIPIENT_EMAIL", "sales-alerts@faishal-leadops.local"
)

SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "").strip()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
EXTERNAL_CRM_WEBHOOK_URL = os.getenv("EXTERNAL_CRM_WEBHOOK_URL", "").strip()

FREEMAIL_DOMAINS = {
    "gmail.com",
    "yahoo.com",
    "hotmail.com",
    "outlook.com",
    "icloud.com",
    "proton.me",
    "protonmail.com",
    "aol.com",
    "mail.com",
}

app = FastAPI(title="AI Lead Qualification & CRM Ops Engine", version="1.0.0")
TEMPLATE_PATH = Path(__file__).parent / "templates" / "dashboard.html"


def get_conn():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def send_smtp_email(to_email: str, subject: str, body: str) -> bool:
    msg = EmailMessage()
    msg["From"] = SMTP_FROM
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
        if SMTP_USER and SMTP_PASS:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)
    return True


def parse_budget_value(budget_str: str) -> int:
    if not budget_str:
        return 0
    s = budget_str.lower().replace(",", "")
    nums = re.findall(r"\d+(?:\.\d+)?k?", s)
    values = []
    for n in nums:
        if n.endswith("k"):
            values.append(int(float(n[:-1]) * 1000))
        else:
            values.append(int(float(n)))
    return max(values) if values else 0


def deterministic_qualify(lead: dict[str, Any]) -> dict[str, Any]:
    """Deterministic, auditable ICP scorer used when LLM_API_KEY is empty or as a fail-safe fallback."""
    email = (lead.get("email") or "").lower()
    domain = email.split("@")[-1] if "@" in email else ""
    is_corp = bool(domain and domain not in FREEMAIL_DOMAINS)
    role = (lead.get("role_title") or "").lower()
    budget_val = parse_budget_value(lead.get("budget_range") or "")
    team_size = (lead.get("team_size") or "").lower()
    message = (lead.get("message") or "").lower()
    company = lead.get("company") or (domain.split(".")[0].title() if is_corp else "your team")
    first_name = (lead.get("full_name") or "there").split()[0]

    score = 10
    reasons = []

    if is_corp:
        score += 15
        reasons.append(f"verified corporate domain ({domain})")
    else:
        reasons.append("free-mail domain")

    if any(k in role for k in ["ceo", "cto", "founder", "vp", "head", "director", "owner", "coo"]):
        score += 22
        reasons.append("decision-maker title")
    elif any(k in role for k in ["manager", "lead", "ops", "marketing", "operations"]):
        score += 10
        reasons.append("operational stakeholder")

    if budget_val >= 5000:
        score += 22
        reasons.append(f"strong budget signal (${budget_val:,})")
    elif budget_val >= 1500:
        score += 12
        reasons.append(f"mid-tier budget (${budget_val:,})")
    elif budget_val > 0:
        score += 5
        reasons.append(f"starter budget (${budget_val:,})")

    if any(k in team_size for k in ["50+", "100", "20-50", "25", "30"]):
        score += 12
        reasons.append(f"scaling team ({team_size})")
    elif any(k in team_size for k in ["5-10", "10-20", "10-50"]):
        score += 5

    urgency = "LOW"
    if any(k in message for k in ["asap", "urgent", "this week", "immediately", "losing leads", "replace zapier", "migrate"]):
        score += 14
        urgency = "HIGH"
        reasons.append("high buying urgency")
    elif any(k in message for k in ["next month", "looking to", "automate", "n8n", "crm", "workflow", "scale"]):
        score += 6
        urgency = "MEDIUM"
        reasons.append("active automation intent")

    score = max(0, min(100, score))
    if score >= 75:
        tier = "HOT"
    elif score >= 45:
        tier = "WARM"
    else:
        tier = "COLD"

    est_deal = budget_val if budget_val > 0 else (4500 if tier == "HOT" else 1500 if tier == "WARM" else 300)
    summary = f"{tier} ICP match ({score}/100): " + ", ".join(reasons[:4]) + "."

    if tier == "HOT":
        angle = "Lead with ROI & 48-hour architecture blueprint; propose 15-min discovery call immediately."
        subject = f"{first_name}, quick blueprint for {company}'s automation workflow"
        body = (
            f"Hi {first_name},\n\n"
            f"Thanks for reaching out about automating workflows for {company}. "
            f"Based on what you shared, we can eliminate the manual bottleneck with a self-hosted n8n + API setup "
            f"featuring deterministic validation, deduplication, and real-time error alerts.\n\n"
            f"I have drafted an initial scope tailored to {company}. Would a quick 15-minute walkthrough tomorrow work "
            f"so we can confirm your exact CRM/tool stack and target go-live date?\n\n"
            f"Best regards,\n"
            f"AI Automation Engineering Team"
        )
    elif tier == "WARM":
        angle = "Share relevant case study + cost-savings breakdown (Zapier/Make -> self-hosted n8n) and schedule 48h check-in."
        subject = f"Ideas to streamline {company}'s workflows (with case study)"
        body = (
            f"Hi {first_name},\n\n"
            f"Great to connect! I reviewed your inquiry for {company} and put together a short outline showing how "
            f"similar teams cut recurring automation fees while keeping 100% ownership of their workflows in Docker.\n\n"
            f"Reply with the top 1–2 repetitive workflows costing your team the most time each week, and I'll send "
            f"back a concise architecture plan and fixed milestone estimate.\n\n"
            f"Best regards,\n"
            f"AI Automation Engineering Team"
        )
    else:
        angle = "Log in CRM nurture sequence; no immediate sales interrupt required."
        subject = f"Resources for getting started with AI workflow automation"
        body = (
            f"Hi {first_name},\n\n"
            f"Thanks for your interest! Here is our quick starter checklist for mapping high-ROI automation "
            f"workflows. Feel free to reply anytime once you have a specific process or timeline in mind.\n\n"
            f"Best regards,\n"
            f"AI Automation Engineering Team"
        )

    return {
        "icp_score": score,
        "tier": tier,
        "urgency": urgency,
        "estimated_deal_value": est_deal,
        "ai_summary": summary,
        "recommended_angle": angle,
        "personalized_subject": subject,
        "personalized_email_body": body,
        "scoring_mode": "deterministic_fallback",
    }


async def llm_qualify(lead: dict[str, Any]) -> dict[str, Any]:
    """Calls configured OpenAI-compatible LLM with strict JSON validation; falls back cleanly on error/missing key."""
    if not LLM_API_KEY:
        return deterministic_qualify(lead)

    system_prompt = (
        "You are a B2B revenue operations analyst. Evaluate the inbound lead and return ONLY valid JSON with keys: "
        "icp_score (int 0-100), tier ('HOT'|'WARM'|'COLD'), urgency ('HIGH'|'MEDIUM'|'LOW'), "
        "estimated_deal_value (int USD), ai_summary (string <= 200 chars), recommended_angle (string <= 200 chars), "
        "personalized_subject (string <= 90 chars), personalized_email_body (string <= 700 chars). "
        "Rules: HOT >= 75, WARM 45-74, COLD < 45. Never invent facts not present in the input."
    )
    payload = {
        "model": LLM_MODEL,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(lead)},
        ],
    }
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=LLM_TIMEOUT_SECONDS) as client:
            resp = await client.post(LLM_API_URL, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            parsed = json.loads(content)

            score = max(0, min(100, int(parsed["icp_score"])))
            tier = "HOT" if score >= 75 else ("WARM" if score >= 45 else "COLD")
            return {
                "icp_score": score,
                "tier": tier,
                "urgency": str(parsed.get("urgency", "MEDIUM")).upper()[:16],
                "estimated_deal_value": max(0, int(parsed.get("estimated_deal_value", 0))),
                "ai_summary": str(parsed.get("ai_summary", ""))[:400],
                "recommended_angle": str(parsed.get("recommended_angle", ""))[:400],
                "personalized_subject": str(parsed.get("personalized_subject", ""))[:200],
                "personalized_email_body": str(parsed.get("personalized_email_body", ""))[:2000],
                "scoring_mode": f"llm:{LLM_MODEL}",
            }
    except Exception:
        fallback = deterministic_qualify(lead)
        fallback["scoring_mode"] = "llm_error_fallback"
        return fallback


@app.get("/health")
def health():
    with get_conn() as conn:
        conn.execute("SELECT 1")
    return {"status": "ok", "service": "leadops-app"}


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return TEMPLATE_PATH.read_text(encoding="utf-8")


@app.get("/api/overview")
def api_overview():
    with get_conn() as conn:
        stats = conn.execute(
            """
            SELECT
                COUNT(*)::int AS total_leads,
                COUNT(*) FILTER (WHERE tier = 'HOT')::int AS hot_leads,
                COUNT(*) FILTER (WHERE tier = 'WARM')::int AS warm_leads,
                COUNT(*) FILTER (WHERE tier = 'COLD')::int AS cold_leads,
                COALESCE(ROUND(AVG(icp_score), 1), 0)::float AS avg_score,
                COALESCE(SUM(estimated_deal_value) FILTER (WHERE tier IN ('HOT', 'WARM')), 0)::int AS pipeline_value,
                COALESCE(SUM(GREATEST(touch_count - 1, 0)), 0)::int AS duplicates_prevented
            FROM leads
            """
        ).fetchone()
        err_count = conn.execute("SELECT COUNT(*)::int AS c FROM workflow_errors").fetchone()["c"]
        leads = conn.execute(
            """
            SELECT id, email, full_name, company, role_title, source, budget_range,
                   icp_score, tier, urgency, estimated_deal_value, ai_summary,
                   scoring_mode, status, touch_count, first_seen_at, last_seen_at
            FROM leads
            ORDER BY last_seen_at DESC
            LIMIT 25
            """
        ).fetchall()
        follow_ups = conn.execute(
            """
            SELECT f.id, l.email, l.company, f.tier, f.action_type, f.subject, f.sla_minutes, f.status, f.created_at
            FROM follow_ups f
            JOIN leads l ON l.id = f.lead_id
            ORDER BY f.created_at DESC
            LIMIT 15
            """
        ).fetchall()
        errors = conn.execute(
            """
            SELECT id, workflow_name, execution_id, failed_node, error_message, alert_sent, created_at
            FROM workflow_errors
            ORDER BY created_at DESC
            LIMIT 10
            """
        ).fetchall()

    stats["error_count"] = err_count
    return {
        "stats": stats,
        "leads": leads,
        "follow_ups": follow_ups,
        "errors": errors,
        "llm_mode": f"live ({LLM_MODEL})" if LLM_API_KEY else "local deterministic scorer ($0 demo mode)",
    }


@app.post("/api/simulate")
async def api_simulate(payload: dict[str, Any]):
    t0 = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(N8N_WEBHOOK_URL, json=payload)
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
            try:
                body = resp.json()
            except Exception:
                body = {"raw": resp.text}
            return {
                "http_status": resp.status_code,
                "elapsed_ms": elapsed_ms,
                "n8n_response": body,
            }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to reach n8n webhook: {exc}")


# ==============================================================================
# Internal Microservice Endpoints Called by n8n Workflows
# ==============================================================================


class DedupRequest(BaseModel):
    email: str
    company_domain: Optional[str] = ""
    source: Optional[str] = "web_form"
    message: Optional[str] = ""


@app.post("/internal/dedup-check")
def internal_dedup_check(req: DedupRequest):
    email = req.email.strip().lower()
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT id, email, full_name, company, icp_score, tier, touch_count, status FROM leads WHERE email = %s",
            (email,),
        ).fetchone()
        if existing:
            updated = conn.execute(
                """
                UPDATE leads
                SET touch_count = touch_count + 1,
                    last_seen_at = NOW()
                WHERE id = %s
                RETURNING id, email, full_name, company, icp_score, tier, touch_count, status
                """,
                (existing["id"],),
            ).fetchone()
            conn.execute(
                """
                INSERT INTO lead_events (lead_id, event_type, channel, deduplicated, payload)
                VALUES (%s, 'duplicate_submission_merged', %s, TRUE, %s::jsonb)
                """,
                (
                    existing["id"],
                    req.source or "web_form",
                    json.dumps({"message_preview": (req.message or "")[:200]}),
                ),
            )
            conn.commit()
            return {"is_duplicate": True, "existing_lead": updated}

    return {"is_duplicate": False, "existing_lead": None}


@app.post("/internal/ai-qualify")
async def internal_ai_qualify(lead: dict[str, Any]):
    return await llm_qualify(lead)


@app.post("/internal/crm-upsert")
async def internal_crm_upsert(payload: dict[str, Any]):
    email = str(payload["email"]).strip().lower()
    domain = email.split("@")[-1] if "@" in email else ""
    is_corp = bool(domain and domain not in FREEMAIL_DOMAINS)
    tier = payload.get("tier", "COLD")
    status = "hot_actioned" if tier == "HOT" else ("warm_sequenced" if tier == "WARM" else "nurture")

    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO leads (
                email, full_name, company, company_domain, role_title, phone,
                source, budget_range, team_size, message, is_corporate_email,
                icp_score, tier, urgency, estimated_deal_value,
                ai_summary, recommended_angle, scoring_mode, status
            ) VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, %s
            )
            ON CONFLICT (email) DO UPDATE SET
                full_name = EXCLUDED.full_name,
                company = COALESCE(NULLIF(EXCLUDED.company, ''), leads.company),
                icp_score = EXCLUDED.icp_score,
                tier = EXCLUDED.tier,
                urgency = EXCLUDED.urgency,
                estimated_deal_value = EXCLUDED.estimated_deal_value,
                ai_summary = EXCLUDED.ai_summary,
                recommended_angle = EXCLUDED.recommended_angle,
                scoring_mode = EXCLUDED.scoring_mode,
                status = EXCLUDED.status,
                touch_count = leads.touch_count + 1,
                last_seen_at = NOW()
            RETURNING id, email, full_name, company, icp_score, tier, urgency, estimated_deal_value, status, touch_count
            """,
            (
                email,
                payload.get("full_name", "Unknown"),
                payload.get("company", ""),
                domain,
                payload.get("role_title", ""),
                payload.get("phone", ""),
                payload.get("source", "web_form"),
                payload.get("budget_range", ""),
                payload.get("team_size", ""),
                payload.get("message", ""),
                is_corp,
                int(payload.get("icp_score", 0)),
                tier,
                payload.get("urgency", "LOW"),
                int(payload.get("estimated_deal_value", 0)),
                payload.get("ai_summary", ""),
                payload.get("recommended_angle", ""),
                payload.get("scoring_mode", "deterministic_fallback"),
                status,
            ),
        ).fetchone()

        conn.execute(
            """
            INSERT INTO lead_events (lead_id, event_type, channel, deduplicated, payload)
            VALUES (%s, 'lead_qualified_and_synced', %s, FALSE, %s::jsonb)
            """,
            (
                row["id"],
                payload.get("source", "web_form"),
                json.dumps(
                    {
                        "icp_score": row["icp_score"],
                        "tier": row["tier"],
                        "scoring_mode": payload.get("scoring_mode", "deterministic_fallback"),
                    }
                ),
            ),
        )
        conn.commit()

    mirrored = False
    if EXTERNAL_CRM_WEBHOOK_URL:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                await client.post(EXTERNAL_CRM_WEBHOOK_URL, json=dict(row))
            mirrored = True
        except Exception:
            mirrored = False

    return {"lead": row, "external_crm_mirrored": mirrored}


@app.post("/internal/send-email")
def internal_send_email(payload: dict[str, Any]):
    lead_id = int(payload["lead_id"])
    to_email = str(payload["to_email"])
    subject = str(payload["subject"])
    body = str(payload["body"])
    tier = str(payload.get("tier", "WARM"))
    sla_minutes = payload.get("sla_minutes")

    sent = send_smtp_email(to_email, subject, body)
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO follow_ups (lead_id, tier, action_type, subject, body, sla_minutes, status)
            VALUES (%s, %s, 'personalized_email', %s, %s, %s, 'sent')
            """,
            (lead_id, tier, subject, body, sla_minutes),
        )
        conn.commit()
    return {"email_sent": sent, "to": to_email, "subject": subject}


@app.post("/internal/send-alert")
async def internal_send_alert(payload: dict[str, Any]):
    lead_id = int(payload["lead_id"])
    full_name = payload.get("full_name", "Unknown")
    company = payload.get("company", "Unknown")
    email = payload.get("email", "")
    score = payload.get("icp_score", 0)
    est_val = payload.get("estimated_deal_value", 0)
    summary = payload.get("ai_summary", "")
    angle = payload.get("recommended_angle", "")

    alert_subject = f"[HOT LEAD | Score {score}/100] {full_name} — {company} (${est_val:,})"
    alert_body = (
        f"PRIORITY HOT LEAD ALERT (SLA: 15 minutes)\n"
        f"===========================================\n"
        f"Name:       {full_name}\n"
        f"Company:    {company}\n"
        f"Email:      {email}\n"
        f"ICP Score:  {score}/100 (HOT)\n"
        f"Est. Value: ${est_val:,}\n\n"
        f"AI Summary:\n{summary}\n\n"
        f"Recommended Sales Angle:\n{angle}\n"
    )
    channels = ["smtp_mailpit"]
    send_smtp_email(ALERT_RECIPIENT_EMAIL, alert_subject, alert_body)

    if SLACK_WEBHOOK_URL:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                await client.post(SLACK_WEBHOOK_URL, json={"text": alert_body})
            channels.append("slack")
        except Exception:
            pass

    if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                await client.post(
                    f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
                    json={"chat_id": TELEGRAM_CHAT_ID, "text": alert_body},
                )
            channels.append("telegram")
        except Exception:
            pass

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO follow_ups (lead_id, tier, action_type, subject, body, sla_minutes, status)
            VALUES (%s, 'HOT', 'sales_hot_alert', %s, %s, 15, 'dispatched')
            """,
            (lead_id, alert_subject, alert_body),
        )
        conn.execute(
            """
            INSERT INTO lead_events (lead_id, event_type, channel, deduplicated, payload)
            VALUES (%s, 'hot_lead_alert_dispatched', %s, FALSE, %s::jsonb)
            """,
            (lead_id, ",".join(channels), json.dumps({"score": score, "sla_minutes": 15})),
        )
        conn.commit()

    return {"alert_dispatched": True, "channels": channels}


@app.post("/internal/schedule-followup")
def internal_schedule_followup(payload: dict[str, Any]):
    lead_id = int(payload["lead_id"])
    tier = str(payload.get("tier", "WARM"))
    hours = int(payload.get("delay_hours", 48))
    scheduled = datetime.now(timezone.utc) + timedelta(hours=hours)
    subject = str(payload.get("subject", f"{hours}h automated check-in"))
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO follow_ups (lead_id, tier, action_type, subject, body, sla_minutes, status, scheduled_for)
            VALUES (%s, %s, 'scheduled_sequence', %s, %s, %s, 'scheduled', %s)
            """,
            (
                lead_id,
                tier,
                subject,
                f"Automated {hours}-hour follow-up queued for {tier} lead.",
                hours * 60,
                scheduled,
            ),
        )
        conn.commit()
    return {"scheduled": True, "scheduled_for": scheduled.isoformat()}


@app.post("/internal/log-error")
async def internal_log_error(payload: dict[str, Any]):
    wf_name = str(payload.get("workflow_name", "Unknown Workflow"))
    exec_id = str(payload.get("execution_id", "n/a"))
    failed_node = str(payload.get("failed_node", "Unknown Node"))
    err_msg = str(payload.get("error_message", "Unhandled execution error"))

    alert_subject = f"[n8n WORKFLOW ERROR] {wf_name} — Node: {failed_node}"
    alert_body = (
        f"N8N EXECUTION FAILURE ALERT\n"
        f"===========================\n"
        f"Workflow:     {wf_name}\n"
        f"Execution ID: {exec_id}\n"
        f"Failed Node:  {failed_node}\n"
        f"Error:        {err_msg}\n"
        f"Timestamp:    {datetime.now(timezone.utc).isoformat()}\n"
    )
    alert_sent = False
    try:
        send_smtp_email(ALERT_RECIPIENT_EMAIL, alert_subject, alert_body)
        alert_sent = True
    except Exception:
        alert_sent = False

    if SLACK_WEBHOOK_URL:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                await client.post(SLACK_WEBHOOK_URL, json={"text": alert_body})
        except Exception:
            pass

    with get_conn() as conn:
        row = conn.execute(
            """
            INSERT INTO workflow_errors (workflow_name, execution_id, failed_node, error_message, raw_payload, alert_sent)
            VALUES (%s, %s, %s, %s, %s::jsonb, %s)
            RETURNING id, created_at
            """,
            (wf_name, exec_id, failed_node, err_msg, json.dumps(payload), alert_sent),
        ).fetchone()
        conn.commit()

    return {"logged": True, "error_id": row["id"], "alert_sent": alert_sent}
