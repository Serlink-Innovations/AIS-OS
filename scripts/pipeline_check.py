"""Read-only daily sales check from ERPNext: stale deals, today's call list, and money."""
import json
import sys
import urllib.error
from datetime import date, timedelta

from erpnext_check import ENV_PATH, get, load_env

DEADLINE = date(2026, 12, 12)
CLIENT_GOAL = 10
STALE_DAYS = 7
CALLS_PER_DAY = 5

# Edit these as the pipeline changes.
PRIORITY_INDUSTRIES = ["Automotive"]
PRIORITY_COMPANIES = {"Car Plus TT"}
EXCLUDED_LEADS = {"CRM-LEAD-2026-00017"}  # Test record
EXCLUDED_INVOICES = {"ACC-SINV-2026-00001"}  # Acme Ltd test invoice

# Amounts use ERPNext's base_* fields, which are in the company currency (TTD).
CURRENCY = "TTD"
VAT_THRESHOLD = 600_000  # T&T VAT registration threshold, sales in any 12 months
VAT_WARNING_SHARE = 0.80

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


def submitted(base, auth, doctype, fields, filters):
    """Submitted (docstatus 1) records, or None if the API user can't read this doctype."""
    try:
        return get(base, auth, "frappe.client.get_list", {
            "doctype": doctype,
            "fields": json.dumps(fields),
            "filters": json.dumps([["docstatus", "=", 1], *filters]),
            "limit_page_length": 0,
        })
    except urllib.error.HTTPError:
        return None


def ttd(amount):
    return f"{CURRENCY} {amount:,.2f}"


def print_money(base, auth, open_opportunities):
    print("\nMONEY")
    no_access = "Can't check: give AIOS Read Only read access to {} in ERPNext"
    since = date.today() - timedelta(days=365)

    invoices = submitted(base, auth, "Sales Invoice",
                         ["name", "posting_date", "base_grand_total", "outstanding_amount", "conversion_rate"],
                         [["is_return", "=", 0]])
    if invoices is None:
        print("- " + no_access.format("Sales Invoice"))
    else:
        invoices = [i for i in invoices if i["name"] not in EXCLUDED_INVOICES]
        recent = [i for i in invoices if date.fromisoformat(str(i["posting_date"])[:10]) >= since]
        # outstanding_amount is in the invoice currency; conversion_rate brings it to TTD.
        unpaid = lambda rows: sum((i.get("outstanding_amount") or 0) * (i.get("conversion_rate") or 1) for i in rows)
        confirmed = sum(i.get("base_grand_total") or 0 for i in recent)
        used = confirmed / VAT_THRESHOLD
        if used >= 1:
            flag = "REGISTER: over the threshold, register for VAT with the BIR"
        elif used >= VAT_WARNING_SHARE:
            flag = f"WARNING: past {VAT_WARNING_SHARE:.0%} ({ttd(VAT_THRESHOLD * VAT_WARNING_SHARE)})"
        else:
            flag = "OK"
        print(f"Confirmed sales, last 12 months ({since.isoformat()} on): {ttd(confirmed)} from {len(recent)} invoices")
        print(f"- Paid: {ttd(confirmed - unpaid(recent))} | Unpaid: {ttd(unpaid(recent))}")
        print(f"- Unpaid on all submitted invoices: {ttd(unpaid(invoices))}")
        print(f"VAT threshold ({ttd(VAT_THRESHOLD)}): {used:.1%} used, "
              f"{ttd(max(VAT_THRESHOLD - confirmed, 0))} room left, {flag}")

    quotations = submitted(base, auth, "Quotation", ["name", "base_grand_total"], [["status", "=", "Open"]])
    print("Expected (not yet invoiced):")
    if quotations is None:
        print("- Quotations: " + no_access.format("Quotation"))
    else:
        print(f"- Open quotations: {ttd(sum(q.get('base_grand_total') or 0 for q in quotations))} ({len(quotations)})")
    valued = sum(o.get("base_opportunity_amount") or o.get("opportunity_amount") or 0 for o in open_opportunities)
    print(f"- Open opportunities: {ttd(valued)} ({len(open_opportunities)}, "
          f"{sum(1 for o in open_opportunities if not o.get('opportunity_amount'))} with no value set)")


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

    print_money(base, auth, open_opportunities)


if __name__ == "__main__":
    main()
