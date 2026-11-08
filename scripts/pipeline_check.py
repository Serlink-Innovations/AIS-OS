"""Read-only daily sales check from ERPNext: stale deals and today's call list."""
import json
import sys
import urllib.error
from datetime import date

from erpnext_check import ENV_PATH, get, load_env

DEADLINE = date(2026, 12, 12)
CLIENT_GOAL = 10
STALE_DAYS = 7
CALLS_PER_DAY = 5

# Edit these as the pipeline changes.
PRIORITY_INDUSTRIES = ["Automotive"]
PRIORITY_COMPANIES = {"Car Plus TT"}
EXCLUDED_LEADS = {"CRM-LEAD-2026-00017"}  # Test record

CLOSED_LEAD_STATUSES = {"Converted", "Do Not Contact", "Lost Quotation"}
CLOSED_OPPORTUNITY_STATUSES = {"Closed", "Lost", "Converted"}


def records(base, auth, doctype):
    return get(base, auth, "frappe.client.get_list", {
        "doctype": doctype,
        "fields": json.dumps(["*"]),
        "limit_page_length": 500,
        "order_by": "modified asc",
    })


def demos_not_queued(base, auth):
    """Lead names the website flagged as waiting on a manual demo. None if comments aren't readable."""
    try:
        comments = get(base, auth, "frappe.client.get_list", {
            "doctype": "Comment",
            "fields": json.dumps(["reference_name"]),
            "filters": json.dumps([["reference_doctype", "=", "Lead"], ["content", "like", "%DEMO NOT QUEUED%"]]),
            "limit_page_length": 500,
        })
    except urllib.error.HTTPError:
        return None
    return {comment["reference_name"] for comment in comments}


def age_days(timestamp):
    return (date.today() - date.fromisoformat(str(timestamp)[:10])).days


def is_priority(lead):
    return lead.get("industry") in PRIORITY_INDUSTRIES or lead.get("company_name") in PRIORITY_COMPANIES


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    env = load_env(ENV_PATH)
    base = env.get("ERPNEXT_URL", "").rstrip("/")
    key = env.get("ERPNEXT_API_KEY")
    secret = env.get("ERPNEXT_API_SECRET")
    if not (base and key and secret):
        sys.exit("Missing ERPNEXT_URL, ERPNEXT_API_KEY, or ERPNEXT_API_SECRET in .env")
    auth = f"token {key}:{secret}"

    try:
        leads = records(base, auth, "Lead")
        opportunities = records(base, auth, "Opportunity")
    except urllib.error.HTTPError as error:
        sys.exit(f"ERPNext read failed: HTTP {error.code}")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach ERPNext: {error.reason}")

    open_leads = [
        lead for lead in leads
        if lead["name"] not in EXCLUDED_LEADS and lead.get("status") not in CLOSED_LEAD_STATUSES
    ]
    open_opportunities = [o for o in opportunities if o.get("status") not in CLOSED_OPPORTUNITY_STATUSES]
    stale_opportunities = [o for o in open_opportunities if age_days(o["modified"]) >= STALE_DAYS]
    uncontacted = [lead for lead in open_leads if lead.get("status") == "Lead"]
    calls = sorted(uncontacted, key=lambda lead: (not is_priority(lead), lead["creation"]))[:CALLS_PER_DAY]

    print(f"PIPELINE CHECK {date.today().isoformat()}")
    print(f"Days to {DEADLINE.isoformat()} ({CLIENT_GOAL}-client goal): {(DEADLINE - date.today()).days}")
    print(f"Open leads: {len(open_leads)} | Not yet worked: {len(uncontacted)} | Open opportunities: {len(open_opportunities)}")

    flagged = demos_not_queued(base, auth)
    print("\nDEMOS NOT QUEUED (visitor is waiting, set up manually)")
    if flagged is None:
        print("- Can't check: give AIOS Read Only read access to Comment in ERPNext")
    else:
        waiting = [lead for lead in uncontacted if lead["name"] in flagged]
        for lead in waiting:
            contact = lead.get("mobile_no") or lead.get("phone") or lead.get("email_id") or "no contact details"
            print(f"- {lead.get('company_name') or lead.get('lead_name')}: {contact}")
        if not waiting:
            print("- None")

    print(f"\nSTALE DEALS ({STALE_DAYS}+ days with no update)")
    for opportunity in stale_opportunities:
        amount = opportunity.get("opportunity_amount") or 0
        value = f"{amount:,.2f}" if amount else "no value set"
        print(f"- {opportunity.get('party_name')}: {age_days(opportunity['modified'])} days, {value}")
    if not stale_opportunities:
        print("- None")

    print("\nCALL TODAY")
    for lead in calls:
        contact = lead.get("mobile_no") or lead.get("phone") or lead.get("email_id") or "no contact details"
        print(f"- {lead.get('company_name') or lead.get('lead_name')} ({lead.get('industry') or 'industry not set'}): {contact}")
    if not calls:
        print("- None")


if __name__ == "__main__":
    main()
