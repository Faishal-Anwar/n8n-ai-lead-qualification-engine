#!/usr/bin/env python3
"""Render unified Dark-Studio 4:3 (1600x1200) Upwork Portfolio cover & detail visuals via headless Chrome."""

import base64
import shutil
import subprocess
from pathlib import Path

PROJ = Path(__file__).resolve().parent.parent
DOCS = PROJ / "docs"
PORTFOLIO_DIR = Path("/home/faishal-anwar/kerjaan/brand-assets/upwork-portfolio")
PORTFOLIO_DIR.mkdir(parents=True, exist_ok=True)

dash_b64 = base64.b64encode((DOCS / "live_dashboard.png").read_bytes()).decode("ascii")

COVER_HTML = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1600px; height: 1200px; overflow: hidden;
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    background:
      radial-gradient(circle at 14% 12%, rgba(16,185,129,0.20), transparent 40%),
      radial-gradient(circle at 88% 16%, rgba(56,189,248,0.18), transparent 38%),
      linear-gradient(160deg, #070b14 0%, #0b1222 55%, #070c17 100%);
    color: #eef4fc;
    padding: 58px 66px 52px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 24px; }}
  .eyebrow {{
    display: inline-flex; align-items: center; gap: 10px;
    font-size: 15px; font-weight: 700; letter-spacing: 0.10em; text-transform: uppercase;
    color: #34d399; background: rgba(16,185,129,0.12); border: 1px solid rgba(16,185,129,0.38);
    padding: 8px 18px; border-radius: 999px; margin-bottom: 18px;
  }}
  h1 {{ font-size: 48px; font-weight: 800; line-height: 1.10; letter-spacing: -0.03em; max-width: 1140px; }}
  h1 span {{ background: linear-gradient(90deg, #34d399, #38bdf8); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
  .sub {{ font-size: 20px; color: #94a3b8; margin-top: 12px; line-height: 1.42; max-width: 1120px; }}
  .stat-pill {{
    background: rgba(15,23,42,0.88); border: 1px solid rgba(56,189,248,0.38);
    border-radius: 18px; padding: 16px 22px; text-align: right; min-width: 235px;
  }}
  .stat-pill .big {{ font-size: 36px; font-weight: 800; color: #34d399; line-height: 1; }}
  .stat-pill .lbl {{ font-size: 13.5px; color: #94a3b8; margin-top: 6px; font-weight: 600; }}
  .frame {{
    position: relative; margin-top: 22px;
    border-radius: 22px; overflow: hidden;
    border: 1.5px solid rgba(56,189,248,0.35);
    box-shadow: 0 28px 80px rgba(0,0,0,0.65), 0 0 0 1px rgba(16,185,129,0.15);
    background: #0a101d;
    height: 760px;
  }}
  .frame-bar {{
    height: 36px; background: #101828; border-bottom: 1px solid #1e2d47;
    display: flex; align-items: center; padding: 0 16px; gap: 8px;
  }}
  .dot {{ width: 11px; height: 11px; border-radius: 50%; }}
  .dot.r {{ background: #fb7185; }} .dot.y {{ background: #fbbf24; }} .dot.g {{ background: #34d399; }}
  .url {{
    margin-left: 14px; font-size: 13px; color: #94a3b8; font-family: ui-monospace, monospace;
    background: #070b14; padding: 4px 14px; border-radius: 7px; border: 1px solid #1f2e48;
  }}
  .frame img {{ width: 100%; height: 724px; object-fit: cover; object-position: top center; display: block; }}
  .bottom {{
    display: flex; justify-content: space-between; align-items: center; margin-top: 22px;
  }}
  .tags {{ display: flex; gap: 12px; flex-wrap: wrap; }}
  .tag {{
    font-size: 15px; font-weight: 600; color: #cbd5e1;
    background: rgba(15,23,42,0.9); border: 1px solid #24344f;
    padding: 9px 18px; border-radius: 10px;
  }}
  .tag b {{ color: #38bdf8; }}
  .sig {{ font-size: 15px; color: #64748b; font-weight: 600; }}
</style></head>
<body>
  <div class="top">
    <div>
      <div class="eyebrow">● Production B2B Automation · Self-Hosted Docker Stack</div>
      <h1>AI Lead Qualification &amp; <span>CRM Sync Engine</span></h1>
      <p class="sub">19-Node n8n Pipeline &middot; PostgreSQL Deduplication &middot; Deterministic AI Scoring &middot; Tiered Follow-Ups &amp; Global Error Alerting</p>
    </div>
    <div class="stat-pill">
      <div class="big">0 Dupes</div>
      <div class="lbl">15m HOT Lead SLA<br/>7/7 E2E Tests Passed</div>
    </div>
  </div>
  <div class="frame">
    <div class="frame-bar">
      <span class="dot r"></span><span class="dot y"></span><span class="dot g"></span>
      <span class="url">self-hosted-docker://leadops-engine &middot; n8n + PostgreSQL + FastAPI + Mailpit SMTP</span>
    </div>
    <img src="data:image/png;base64,{dash_b64}" alt="Live Lead Ops Console" />
  </div>
  <div class="bottom">
    <div class="tags">
      <span class="tag"><b>n8n</b> 19-Node + Error Handler</span>
      <span class="tag"><b>PostgreSQL</b> Idempotent CRM</span>
      <span class="tag"><b>OpenAI / Claude</b> Schema Gate</span>
      <span class="tag"><b>SMTP / Slack / Telegram</b> Alerts</span>
    </div>
    <div class="sig">Live Production Demo · 100% Client-Owned Stack</div>
  </div>
</body></html>
"""

DETAIL_HTML = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1600px; height: 1200px; overflow: hidden;
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    background:
      radial-gradient(circle at 12% 10%, rgba(56,189,248,0.14), transparent 36%),
      radial-gradient(circle at 88% 88%, rgba(16,185,129,0.15), transparent 40%),
      #070b14;
    color: #e8f0fa;
    padding: 44px 54px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .hdr {{ display: flex; justify-content: space-between; align-items: flex-end; padding-bottom: 18px; border-bottom: 1px solid #1c2a42; }}
  .hdr h1 {{ font-size: 34px; font-weight: 800; letter-spacing: -0.02em; }}
  .hdr p {{ font-size: 15px; color: #94a3b8; margin-top: 5px; }}
  .chips {{ display: flex; gap: 10px; }}
  .chip {{ font-size: 13px; font-weight: 700; padding: 6px 14px; border-radius: 999px; background: rgba(16,185,129,0.13); border: 1px solid rgba(16,185,129,0.38); color: #6ee7b7; }}
  .chip.c {{ background: rgba(56,189,248,0.13); border-color: rgba(56,189,248,0.38); color: #7dd3fc; }}

  .arch {{
    margin-top: 18px; background: #0c1322; border: 1px solid #1e2d48; border-radius: 18px; padding: 20px 22px;
  }}
  .arch-title {{ font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: .09em; color: #38bdf8; margin-bottom: 14px; display: flex; justify-content: space-between; }}
  .stages {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }}
  .stage {{
    background: #10192c; border: 1px solid #223454; border-radius: 14px; padding: 15px 16px; position: relative;
  }}
  .stage.s1 {{ border-top: 3px solid #38bdf8; }}
  .stage.s2 {{ border-top: 3px solid #a855f7; }}
  .stage.s3 {{ border-top: 3px solid #10b981; }}
  .stage.s4 {{ border-top: 3px solid #f59e0b; }}
  .st-num {{ font-size: 11.5px; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; color: #94a3b8; margin-bottom: 6px; }}
  .st-name {{ font-size: 16.5px; font-weight: 700; margin-bottom: 10px; color: #f8fafc; }}
  .nodes {{ display: flex; flex-direction: column; gap: 7px; }}
  .node {{
    font-size: 12.5px; background: #09101d; border: 1px solid #1f304d; border-radius: 8px;
    padding: 7px 10px; color: #cbd5e1; display: flex; justify-content: space-between; align-items: center;
  }}
  .node span.b {{ font-size: 10.5px; font-weight: 700; padding: 2px 7px; border-radius: 5px; background: rgba(56,189,248,0.14); color: #7dd3fc; }}
  .node span.b.g {{ background: rgba(16,185,129,0.16); color: #34d399; }}
  .node span.b.a {{ background: rgba(245,158,11,0.16); color: #fbbf24; }}
  .node span.b.r {{ background: rgba(244,63,94,0.16); color: #fda4af; }}

  .err-bar {{
    margin-top: 12px; background: rgba(244,63,94,0.08); border: 1px dashed rgba(244,63,94,0.42);
    border-radius: 10px; padding: 9px 14px; font-size: 13px; color: #fecdd3;
    display: flex; justify-content: space-between; align-items: center;
  }}
  .err-bar strong {{ color: #fb7185; }}

  .lower {{ display: grid; grid-template-columns: 1.55fr 1fr; gap: 18px; margin-top: 18px; flex: 1; }}
  .shot-box {{
    background: #0c1322; border: 1px solid #223454; border-radius: 16px; overflow: hidden;
    display: flex; flex-direction: column;
  }}
  .shot-hdr {{
    padding: 10px 16px; background: #111b2e; border-bottom: 1px solid #1f2f4c;
    font-size: 12.5px; font-weight: 700; color: #93c5fd; display: flex; justify-content: space-between;
  }}
  .shot-box img {{ width: 100%; height: 472px; object-fit: cover; object-position: top center; display: block; }}

  .proof-col {{ display: flex; flex-direction: column; gap: 14px; }}
  .pcard {{
    background: #0c1322; border: 1px solid #1e2d48; border-radius: 16px; padding: 18px 20px; flex: 1;
  }}
  .pcard h3 {{ font-size: 14px; text-transform: uppercase; letter-spacing: .07em; color: #34d399; margin-bottom: 12px; }}
  .plist {{ list-style: none; display: flex; flex-direction: column; gap: 9px; font-size: 13.5px; color: #cbd5e1; line-height: 1.38; }}
  .plist li::before {{ content: "✓ "; color: #34d399; font-weight: 800; }}
  .metrics {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }}
  .m {{ background: #101a2d; border: 1px solid #223454; border-radius: 11px; padding: 12px 14px; }}
  .m .v {{ font-size: 24px; font-weight: 800; color: #38bdf8; }}
  .m .v.g {{ color: #34d399; }}
  .m .l {{ font-size: 12px; color: #94a3b8; margin-top: 3px; }}
</style></head>
<body>
  <div class="hdr">
    <div>
      <h1>AI Lead Qualification &amp; CRM Automation — Architecture &amp; Live Proof</h1>
      <p>End-to-end self-hosted B2B lead routing built with n8n (Docker), PostgreSQL, FastAPI, OpenAI/Claude API &amp; Mailpit SMTP</p>
    </div>
    <div class="chips">
      <span class="chip">19-Node n8n Pipeline</span>
      <span class="chip c">4-Container Docker Stack</span>
    </div>
  </div>

  <div class="arch">
    <div class="arch-title">
      <span>Production n8n Workflow Topology (01_ai_lead_intake_qualification.json + 02_error_handler_alerting.json)</span>
      <span style="color:#64748b">Zero Hardcoded Secrets · Full Audit Trail</span>
    </div>
    <div class="stages">
      <div class="stage s1">
        <div class="st-num">Stage 01</div>
        <div class="st-name">Intake &amp; Dedup Guard</div>
        <div class="nodes">
          <div class="node"><span>Webhook: Lead Intake</span><span class="b">POST</span></div>
          <div class="node"><span>Sanitize &amp; Email Gate</span><span class="b r">400</span></div>
          <div class="node"><span>PostgreSQL Dedup Check</span><span class="b">SQL</span></div>
          <div class="node"><span>Merge Touch Count</span><span class="b g">200</span></div>
        </div>
      </div>
      <div class="stage s2">
        <div class="st-num">Stage 02</div>
        <div class="st-name">AI Scoring &amp; Gate</div>
        <div class="nodes">
          <div class="node"><span>OpenAI / Claude Scorer</span><span class="b">LLM</span></div>
          <div class="node"><span>Zero-Cost Local Fallback</span><span class="b g">Safe</span></div>
          <div class="node"><span>JSON Schema Validator</span><span class="b">0-100</span></div>
          <div class="node"><span>Tier Classifier</span><span class="b a">H/W/C</span></div>
        </div>
      </div>
      <div class="stage s3">
        <div class="st-num">Stage 03</div>
        <div class="st-name">CRM Upsert &amp; Switch</div>
        <div class="nodes">
          <div class="node"><span>Atomic Postgres Upsert</span><span class="b g">ACID</span></div>
          <div class="node"><span>Optional HubSpot/Sheets</span><span class="b">API</span></div>
          <div class="node"><span>Attach CRM Lead ID</span><span class="b">JS</span></div>
          <div class="node"><span>Route by ICP Tier</span><span class="b a">Switch</span></div>
        </div>
      </div>
      <div class="stage s4">
        <div class="st-num">Stage 04</div>
        <div class="st-name">Tiered Actions &amp; SLA</div>
        <div class="nodes">
          <div class="node"><span>HOT: Email + Sales Alert</span><span class="b g">15m</span></div>
          <div class="node"><span>WARM: Case Study + 48h</span><span class="b a">Seq</span></div>
          <div class="node"><span>COLD: Quiet Nurture Log</span><span class="b">CRM</span></div>
          <div class="node"><span>Structured JSON Reply</span><span class="b g">200</span></div>
        </div>
      </div>
    </div>
    <div class="err-bar">
      <span><strong>Workflow 02 — Global Error Trigger:</strong> Catches any node failure &rarr; logs Execution ID, node name &amp; error payload to PostgreSQL <code>workflow_errors</code> &rarr; sends instant incident alert.</span>
      <span style="font-weight:700;color:#fda4af">Zero Silent Failures</span>
    </div>
  </div>

  <div class="lower">
    <div class="shot-box">
      <div class="shot-hdr">
        <span>Live Execution Proof — Lead Ops Console &amp; PostgreSQL CRM</span>
        <span style="color:#34d399">● Live Container Capture</span>
      </div>
      <img src="data:image/png;base64,{dash_b64}" alt="Live Console" />
    </div>
    <div class="proof-col">
      <div class="pcard">
        <h3>Verified E2E Test Results</h3>
        <div class="metrics">
          <div class="m"><div class="v g">7 / 7</div><div class="l">Automated Assertions Passed</div></div>
          <div class="m"><div class="v">100%</div><div class="l">Duplicate Contacts Blocked</div></div>
          <div class="m"><div class="v g">15 min</div><div class="l">HOT Lead Alert SLA</div></div>
          <div class="m"><div class="v">HTTP 400</div><div class="l">Malformed Payload Rejected</div></div>
        </div>
      </div>
      <div class="pcard">
        <h3>Business Value Delivered</h3>
        <ul class="plist">
          <li>Eliminates duplicate CRM records across Webflow, Typeform &amp; Ads via case-insensitive PostgreSQL idempotency.</li>
          <li>Replaces $200–$500/mo Zapier/Make plans with a client-owned Docker Compose stack.</li>
          <li>Enforces strict JSON validation &amp; fallback scoring so LLM errors never break lead intake.</li>
          <li>Pluggable into OpenAI, Claude, Gemini, HubSpot, Airtable, Slack, Telegram &amp; SMTP via <code>.env</code>.</li>
        </ul>
      </div>
    </div>
  </div>
</body></html>
"""


def render_html(html: str, out_png: Path):
    tmp = DOCS / f"_tmp_{out_png.stem}.html"
    tmp.write_text(html, encoding="utf-8")
    subprocess.run(
        [
            "google-chrome",
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--window-size=1600,1200",
            "--hide-scrollbars",
            f"--screenshot={out_png}",
            tmp.as_uri(),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    tmp.unlink(missing_ok=True)


def main():
    cover = DOCS / "portfolio_03_leadops_cover.png"
    detail = DOCS / "portfolio_03_leadops_detail_en.png"
    render_html(COVER_HTML, cover)
    render_html(DETAIL_HTML, detail)
    shutil.copy2(cover, PORTFOLIO_DIR / cover.name)
    shutil.copy2(detail, PORTFOLIO_DIR / detail.name)
    print(f"Rendered: {cover} ({cover.stat().st_size // 1024} KB)")
    print(f"Rendered: {detail} ({detail.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
