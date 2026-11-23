"""Free outreach page: one-click WhatsApp and email drafts for ERPNext leads not yet contacted.

Reads leads from ERPNext (read-only). Writes a local HTML page with a wa.me link and a
mailto link per lead, each prefilled with an industry-tailored message. You review and press
send yourself, so there's no paid API and no risk of WhatsApp banning the number.

Usage: python scripts/outreach_links.py [output.html]
The page holds lead phone numbers and emails. Keep it out of the repo.
"""
import html
import json
import re
import sys
import tempfile
import urllib.parse
from pathlib import Path

from erpnext_check import ENV_PATH, get, load_env
from pipeline_check import EXCLUDED_LEADS, is_priority

SENDER = "Kaleb"
COMPANY = "Serlink Innovations"
SIGNATURE = "Kaleb\nSerlink Innovations Ltd.\nWhatsApp +1 (868) 730-9322\nserlink.tech"

HOOKS = {
    "Construction": "For construction firms, that means materials, costs and progress tracked per project in one place.",
    "Packaging": "For packaging companies, that means raw materials, production and finished stock tracked together, with invoices linked to stock.",
    "Manufacturing": "For manufacturers, that means raw materials, production and finished stock tracked together, with invoices linked to stock.",
    "Distribution": "For distributors, that means live stock across locations, purchase orders and invoicing in one place.",
    "Automotive": "For auto shops, that means a job card for every repair, parts stock and invoicing linked together.",
}
DEFAULT_HOOK = "For most small businesses, that means swapping spreadsheets and paper for one system."


def whatsapp_text(company, hook):
    return (
        f"Good day, this is {SENDER} from {COMPANY}. We set up ERPNext for businesses in T&T: "
        f"one system for stock, quotes, invoicing, purchasing and payments.\n\n{hook}\n\n"
        f"Would you be open to a free 20 minute chat to see if it fits {company}? "
        "If someone else handles operations, could you point me to them?"
    )


def email_text(company, hook):
    subject = f"ERPNext for {company}"
    body = (
        "Good day,\n\n"
        f"I'm {SENDER} from {COMPANY}. We set up and support ERPNext for businesses in Trinidad and Tobago. "
        "It's one system for stock, quotes, invoicing, purchasing and payments, billed locally in TTD.\n\n"
        f"{hook}\n\n"
        f"Would you be open to a free 20 minute call to see if it fits {company}? "
        "I can also set up a demo with your own products so you can try it first.\n\n"
        "If you'd rather not hear from me, just reply and I won't follow up.\n\n"
        f"{SIGNATURE}"
    )
    return subject, body


def wa_number(raw):
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 7:
        digits = "1868" + digits
    elif len(digits) == 10 and digits.startswith("868"):
        digits = "1" + digits
    return digits if len(digits) == 11 else None


def card(lead):
    company = lead.get("company_name") or lead.get("lead_name") or lead["name"]
    industry = lead.get("industry") or "Industry not set"
    hook = HOOKS.get(lead.get("industry"), DEFAULT_HOOK)
    number = wa_number(lead.get("mobile_no") or lead.get("whatsapp_no") or lead.get("phone"))
    email = lead.get("email_id")
    links = []
    if number:
        wa = f"https://wa.me/{number}?text={urllib.parse.quote(whatsapp_text(company, hook))}"
        links.append(f'<a class="btn wa" href="{html.escape(wa)}" target="_blank" rel="noopener">WhatsApp</a>')
    if email:
        subject, body = email_text(company, hook)
        mail = f"mailto:{email}?subject={urllib.parse.quote(subject)}&body={urllib.parse.quote(body)}"
        links.append(f'<a class="btn em" href="{html.escape(mail)}">Email</a>')
    if not links:
        links.append('<span class="none">No usable phone or email</span>')
    star = ' <span class="tag">priority</span>' if is_priority(lead) else ""
    return (
        f'<li><label><input type="checkbox" data-id="{lead["name"]}"> '
        f'<strong>{html.escape(company)}</strong>{star}<br><small>{html.escape(industry)} · {lead["name"]}</small></label>'
        f'<div class="links">{"".join(links)}</div></li>'
    )


PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lead Outreach</title><style>
:root{{--bg:#fff;--fg:#111;--muted:#666;--line:#ddd;--blue:#224C8D}}
@media (prefers-color-scheme:dark){{:root{{--bg:#111;--fg:#eee;--muted:#999;--line:#333;--blue:#5b8bd6}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.4 system-ui,sans-serif;max-width:720px;margin:0 auto;padding:16px}}
ul{{list-style:none;padding:0}}li{{border-bottom:1px solid var(--line);padding:12px 0;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}}
small,.none{{color:var(--muted)}}.links{{display:flex;gap:8px;align-items:center}}
.btn{{padding:6px 12px;border-radius:6px;text-decoration:none;color:#fff}}.wa{{background:#1f8f4e}}.em{{background:var(--blue)}}
.tag{{font-size:12px;background:var(--blue);color:#fff;border-radius:4px;padding:1px 6px}}
li:has(input:checked){{opacity:.45}}
</style></head><body>
<h1>Lead outreach</h1>
<p>{count} leads not yet contacted. Tick each one after you send. Then set its status to <b>Open</b> in ERPNext so the daily pipeline check stops listing it.</p>
<ul>{items}</ul>
<script>
document.querySelectorAll('input[data-id]').forEach(function(box){{
  try{{box.checked=localStorage.getItem('sent-'+box.dataset.id)==='1'}}catch(e){{}}
  box.addEventListener('change',function(){{try{{localStorage.setItem('sent-'+box.dataset.id,box.checked?'1':'0')}}catch(e){{}}}});
}});
</script></body></html>"""


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    env = load_env(ENV_PATH)
    base = env.get("ERPNEXT_URL", "").rstrip("/")
    key, secret = env.get("ERPNEXT_API_KEY"), env.get("ERPNEXT_API_SECRET")
    if not (base and key and secret):
        sys.exit("Missing ERPNEXT_URL, ERPNEXT_API_KEY, or ERPNEXT_API_SECRET in .env")

    leads = get(base, f"token {key}:{secret}", "frappe.client.get_list", {
        "doctype": "Lead",
        "fields": json.dumps(["*"]),
        "filters": json.dumps([["status", "=", "Lead"]]),
        "limit_page_length": 500,
        "order_by": "creation asc",
    })
    leads = [lead for lead in leads if lead["name"] not in EXCLUDED_LEADS]
    leads.sort(key=lambda lead: not is_priority(lead))

    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.gettempdir()) / "serlink-outreach.html"
    out.write_text(PAGE.format(count=len(leads), items="".join(card(lead) for lead in leads)), encoding="utf-8")
    print(f"{len(leads)} leads written to {out}")


if __name__ == "__main__":
    main()
