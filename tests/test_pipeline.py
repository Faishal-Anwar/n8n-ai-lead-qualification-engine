#!/usr/bin/env python3
"""End-to-end verification suite for the AI Lead Qualification & CRM Automation Engine."""

import json
import sys
import urllib.error
import urllib.request

WEBHOOK_URL = "http://127.0.0.1:5680/webhook/lead-intake"
OVERVIEW_URL = "http://127.0.0.1:8090/api/overview"
MAILPIT_URL = "http://127.0.0.1:8026/api/v1/messages"


def post_json(url: str, payload: dict):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def get_json(url: str):
    with urllib.request.urlopen(url, timeout=15) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def main():
    print("Running 5 end-to-end live webhook tests against n8n...")

    # 1. HOT Enterprise Lead
    st, res = post_json(WEBHOOK_URL, {
        "full_name": "Elena Rostova",
        "email": "elena.rostova@apexlogistics.io",
        "company": "Apex Logistics",
        "role_title": "VP of Operations",
        "budget_range": "$8,000 - $12,000",
        "team_size": "50+ employees",
        "source": "webflow_demo_form",
        "message": "We are losing leads daily and paying $650/mo on Zapier. Need to migrate to self-hosted n8n ASAP this week."
    })
    print("1. HOT Lead:      ", st, res)
    assert st == 200 and res["tier"] == "HOT" and res["icp_score"] >= 75 and not res["deduplicated"]

    # 2. Duplicate Submission of Same Lead (Case-Insensitive Check)
    st, res = post_json(WEBHOOK_URL, {
        "full_name": "Elena Rostova",
        "email": "ELENA.ROSTOVA@apexlogistics.io",
        "company": "Apex Logistics",
        "source": "facebook_lead_ad",
        "message": "Duplicate form submit from mobile"
    })
    print("2. Duplicate Guard:", st, res)
    assert st == 200 and res["deduplicated"] is True and res["touch_count"] >= 2

    # 3. WARM Marketing Agency Lead
    st, res = post_json(WEBHOOK_URL, {
        "full_name": "Marcus Vance",
        "email": "marcus@brightscale.co",
        "company": "BrightScale Marketing",
        "role_title": "Operations Manager",
        "budget_range": "$2,000",
        "team_size": "10-20 employees",
        "source": "linkedin_inbound",
        "message": "Looking to automate our client onboarding and CRM sync next month using n8n."
    })
    print("3. WARM Lead:     ", st, res)
    assert st == 200 and res["tier"] == "WARM" and 45 <= res["icp_score"] < 75

    # 4. COLD Freemail Lead
    st, res = post_json(WEBHOOK_URL, {
        "full_name": "Alex Curious",
        "email": "alex.curious99@gmail.com",
        "role_title": "Student",
        "budget_range": "$0",
        "source": "blog_newsletter",
        "message": "Just checking free templates."
    })
    print("4. COLD Lead:     ", st, res)
    assert st == 200 and res["tier"] == "COLD" and res["icp_score"] < 45

    # 5. Invalid Payload (HTTP 400 Guard)
    st, res = post_json(WEBHOOK_URL, {
        "full_name": "Bad Bot",
        "email": "not-an-email"
    })
    print("5. Invalid Guard: ", st, res)
    assert st == 400 and res["status"] == "rejected"

    # 6. Verify PostgreSQL Overview + Mailpit Delivered Emails
    _, ov = get_json(OVERVIEW_URL)
    print("6. CRM Overview:  ", ov["stats"])
    assert ov["stats"]["total_leads"] >= 3
    assert ov["stats"]["hot_leads"] >= 1
    assert ov["stats"]["warm_leads"] >= 1
    assert ov["stats"]["cold_leads"] >= 1
    assert ov["stats"]["duplicates_prevented"] >= 1

    _, mp = get_json(MAILPIT_URL)
    print(f"7. Mailpit Inbox:  {mp.get('total', 0)} emails captured (HOT email + HOT alert + WARM email)")
    assert mp.get("total", 0) >= 3

    print("\nALL 7 END-TO-END ASSERTIONS PASSED!")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"TEST FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
