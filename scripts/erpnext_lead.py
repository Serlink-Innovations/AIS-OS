"""Create ERPNext Leads safely. Create only: never edits or deletes.

Usage:
  python scripts/erpnext_lead.py <leads.json>            # dry run: validate + duplicate check
  python scripts/erpnext_lead.py <leads.json> --apply    # create the leads that pass

JSON: {"leads": [{"lead_name": "Jane Doe", "company_name": "Doe Hardware Ltd",
                  "email_id": "jane@doehardware.tt", "mobile_no": "+1 868 555 0100",
                  "evidence": "Met at TTMA mixer 2026-11-30; asked for an ERPNext demo"}]}

Safeguards (enforced here, shared by the CLI and SIAIOS):
- Allowed fields only. Every value is cleaned and length-checked. Text that carries markup,
  template code ({{ }}, {% %}), control characters, or instruction-like phrasing is refused.
- Every lead needs a person or company name, at least one way to contact them, and
  `evidence`: where the lead came from. Evidence is saved as a note on the Lead.
- Duplicate check against existing Leads, Customers and Contacts (same email, same phone,
  same or near-same company, same person at the same company) and within the batch.
- New leads are always status "Lead", "Unqualified". Nothing else can be set.
- At most 5 leads per run and 20 per day for the API user.
- Every check is repeated at write time; a lead that fails anything is skipped, never forced.
"""
import difflib
import html
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

from erpnext_check import ENV_PATH, load_env

MAX_PER_RUN = 5
MAX_PER_DAY = 20
SIMILAR_COMPANY = 0.88
FIELDS = {  # field: (max length, kind)
    "lead_name": (120, "name"),
    "company_name": (140, "name"),
    "email_id": (140, "email"),
    "mobile_no": (25, "phone"),
    "whatsapp_no": (25, "phone"),
    "phone": (25, "phone"),
    "website": (200, "url"),
    "city": (60, "name"),
    "country": (60, "name"),
    "industry": (80, "name"),
    "source": (80, "name"),
    "evidence": (500, "text"),
}
CONTACT_FIELDS = ("email_id", "mobile_no", "whatsapp_no", "phone", "website")
SUSPICIOUS = re.compile(
    r"ignore (all |any |the )?(previous|prior|above)|disregard|system prompt|you are (now )?an? |"
    r"\bassistant\s*:|\buser\s*:|<\s*/?\s*\w+[^>]*>|\{\{|\}\}|\{%|%\}|`|javascript:|data:text|"
    r"\bapi[_ -]?key\b|\bpassword\b|\btoken\b|\bsecret\b",
    re.I)
COMPANY_NOISE = r"\b(the|ltd|limited|inc|incorporated|co|company|corp|corporation|llc|plc|group|enterprises?|services?|tt|trinidad|tobago)\b"


# ---------------------------------------------------------------- validation

def clean(value):
    text = unicodedata.normalize("NFKC", str(value))
    if any(unicodedata.category(c) in ("Cc", "Cf") and c not in "\t\n" for c in text):
        raise ValueError("contains control or hidden characters")
    return re.sub(r"\s+", " ", text).strip()


def digits(phone):
    return re.sub(r"\D", "", phone or "")


def company_key(name):
    t = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    t = re.sub(r"&", " and ", t)
    t = re.sub(COMPANY_NOISE, " ", re.sub(r"[^a-z0-9& ]+", " ", t))
    return " ".join(t.split())


def person_key(name):
    t = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z ]+", " ", t).split())


def validate(raw):
    """Return (lead, problems). `lead` holds only cleaned, allowed fields."""
    problems, lead = [], {}
    if not isinstance(raw, dict):
        return {}, ["not an object"]
    for key in raw:
        if key not in FIELDS:
            problems.append(f"field '{key}' is not allowed")
    for key, (limit, kind) in FIELDS.items():
        if raw.get(key) in (None, ""):
            continue
        if not isinstance(raw[key], (str, int)) or isinstance(raw[key], bool):
            problems.append(f"{key}: must be text")
            continue
        try:
            value = clean(raw[key])
        except ValueError as error:
            problems.append(f"{key}: {error}")
            continue
        if not value:
            continue
        if len(value) > limit:
            problems.append(f"{key}: longer than {limit} characters")
            continue
        if SUSPICIOUS.search(value):
            problems.append(f"{key}: looks like markup, code or instructions, not lead data")
            continue
        if kind == "name":
            if re.search(r"https?:|www\.|@", value, re.I) or len(value.split()) > 12:
                problems.append(f"{key}: doesn't look like a name")
                continue
        elif kind == "email":
            value = value.lower()
            if not re.fullmatch(r"[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}", value):
                problems.append(f"{key}: not a valid email address")
                continue
        elif kind == "phone":
            if not re.fullmatch(r"\+?[\d\s().-]+", value) or not 7 <= len(digits(value)) <= 15:
                problems.append(f"{key}: not a valid phone number")
                continue
            if len(digits(value)) == 7:  # local T&T number
                value = "+1 868 " + digits(value)[:3] + " " + digits(value)[3:]
        elif kind == "url":
            if not re.match(r"https?://", value, re.I):
                value = "https://" + value
            parts = urllib.parse.urlsplit(value)
            if parts.username or parts.password or not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", parts.hostname or ""):
                problems.append(f"{key}: not a plain website address")
                continue
        lead[key] = value
    if not (lead.get("lead_name") or lead.get("company_name")):
        problems.append("needs a person name (lead_name) or a company_name")
    if not any(lead.get(k) for k in CONTACT_FIELDS):
        problems.append("needs at least one of email_id, mobile_no, whatsapp_no, phone or website")
    if len(lead.get("evidence", "")) < 10:
        problems.append("needs evidence: where this lead came from (10+ characters)")
    return lead, problems


# ---------------------------------------------------------------- ERPNext

class ERPNext:
    def __init__(self):
        env = load_env(ENV_PATH)
        self.base = env.get("ERPNEXT_URL", "").rstrip("/")
        if not (self.base and env.get("ERPNEXT_API_KEY") and env.get("ERPNEXT_API_SECRET")):
            raise RuntimeError("Missing ERPNEXT_URL, ERPNEXT_API_KEY, or ERPNEXT_API_SECRET in .env")
        self._auth = f"token {env['ERPNEXT_API_KEY']}:{env['ERPNEXT_API_SECRET']}"

    def call(self, path, params=None, body=None):
        url = self.base + path + ("?" + urllib.parse.urlencode(params) if params else "")
        headers = {"Authorization": self._auth, "Accept": "application/json", "User-Agent": "serlink-aios/1.0"}
        data = json.dumps(body).encode() if body is not None else None
        if data:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)

    def rows(self, doctype, fields, filters=None):
        params = {"fields": json.dumps(fields), "limit_page_length": 100000}
        if filters:
            params["filters"] = json.dumps(filters)
        try:
            return self.call("/api/resource/" + urllib.parse.quote(doctype), params)["data"]
        except urllib.error.HTTPError as error:
            if error.code == 403:
                return None  # no read access: reported, not silently ignored
            raise

    def user(self):
        return self.call("/api/method/frappe.auth.get_logged_user")["message"]


def existing_records(erp):
    leads = erp.rows("Lead", ["name", "lead_name", "company_name", "email_id", "mobile_no", "whatsapp_no", "phone", "status"])
    if leads is None:
        raise RuntimeError("Cannot read Leads, so duplicates can't be checked. Nothing was created.")
    customers = erp.rows("Customer", ["name", "customer_name"]) or []
    contacts = erp.rows("Contact", ["name", "email_id", "mobile_no", "phone"]) or []
    return leads, customers, contacts


def duplicates(lead, leads, customers, contacts):
    found = []
    email = lead.get("email_id")
    phones = {digits(lead.get(k))[-7:] for k in ("mobile_no", "whatsapp_no", "phone") if lead.get(k)}
    company = company_key(lead.get("company_name"))
    person = person_key(lead.get("lead_name"))
    for row in leads:
        label = f"Lead {row['name']} ({row.get('lead_name') or row.get('company_name')}, {row.get('status')})"
        row_phones = {digits(row.get(k))[-7:] for k in ("mobile_no", "whatsapp_no", "phone") if digits(row.get(k))}
        if email and (row.get("email_id") or "").lower() == email:
            found.append(f"same email as {label}")
        elif phones & row_phones:
            found.append(f"same phone as {label}")
        elif company and company_key(row.get("company_name")) == company:
            found.append(f"same company as {label}")
        elif company and company_key(row.get("company_name")) and \
                difflib.SequenceMatcher(None, company, company_key(row.get("company_name"))).ratio() >= SIMILAR_COMPANY:
            found.append(f"company very similar to {label}")
        elif person and not company and person_key(row.get("lead_name")) == person:
            found.append(f"same person name as {label}")
    for row in customers:
        if company and company_key(row.get("customer_name")) == company:
            found.append(f"already a Customer: {row['name']}")
    for row in contacts:
        row_phones = {digits(row.get(k))[-7:] for k in ("mobile_no", "phone") if digits(row.get(k))}
        if (email and (row.get("email_id") or "").lower() == email) or phones & row_phones:
            found.append(f"matches Contact {row['name']}")
    return found


def created_today(erp, user):
    rows = erp.rows("Lead", ["name"], [["owner", "=", user], ["creation", ">=", date.today().isoformat()]])
    return len(rows or [])


def review(raw_leads, erp):
    """Validate and duplicate-check a batch. Returns a report; writes nothing."""
    if not isinstance(raw_leads, list) or not raw_leads:
        raise ValueError("Give a list of one or more leads.")
    if len(raw_leads) > MAX_PER_RUN:
        raise ValueError(f"At most {MAX_PER_RUN} leads at a time; got {len(raw_leads)}.")
    leads, customers, contacts = existing_records(erp)
    user = erp.user()
    today = created_today(erp, user)
    report, accepted = [], []
    for i, raw in enumerate(raw_leads, 1):
        lead, problems = validate(raw)
        if not problems:
            problems = duplicates(lead, leads, customers, contacts)
            problems += [f"duplicate of lead {j} in this batch" for j, other in accepted
                         if duplicates(lead, [dict(other, name=f"#{j}", status="new")], [], [])]
        # Only cleaned, validated text is echoed back, so refused input never reaches the AI again.
        label = lead.get("company_name") or lead.get("lead_name") or f"lead {i}"
        ok = not problems
        if ok and today + len(accepted) >= MAX_PER_DAY:
            ok, problems = False, [f"daily limit of {MAX_PER_DAY} AI-created leads reached"]
        if ok:
            accepted.append((i, lead))
        report.append({"index": i, "label": label, "ok": ok, "lead": lead, "problems": problems})
    return report


def create(raw_leads, erp):
    """Re-run every check, then create the leads that pass. Returns a per-lead result."""
    results = []
    for item in review(raw_leads, erp):
        if not item["ok"]:
            results.append({"label": item["label"], "created": None, "skipped": item["problems"]})
            continue
        lead = dict(item["lead"])
        evidence = lead.pop("evidence")
        doc = dict(lead, status="Lead", qualification_status="Unqualified",
                   notes=[{"note": f"<p>Added by SIAIOS (AI) through scripts/erpnext_lead.py. "
                                   f"Source evidence: {html.escape(evidence)}</p>"}])
        try:
            made = erp.call("/api/resource/Lead", body=doc)["data"]
            results.append({"label": item["label"], "created": made["name"], "skipped": None})
        except urllib.error.HTTPError as error:
            detail = error.read().decode(errors="replace")[:300]
            results.append({"label": item["label"], "created": None, "skipped": [f"ERPNext refused: HTTP {error.code} {detail}"]})
    return results


# ---------------------------------------------------------------- CLI

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1 or set(flags) - {"--apply"}:
        sys.exit(__doc__)
    try:
        data = json.loads(Path(args[0]).read_text(encoding="utf-8"))
        raw = data["leads"] if isinstance(data, dict) else None
        erp = ERPNext()
        if "--apply" not in flags:
            print("DRY RUN (pass --apply to create)")
            for r in review(raw, erp):
                print(f"  {'ok    ' if r['ok'] else 'refuse'} {r['label']}")
                for p in r["problems"]:
                    print(f"           - {p}")
            return
        print("APPLYING")
        for r in create(raw, erp):
            if r["created"]:
                print(f"  created {r['created']}  {r['label']}")
            else:
                print(f"  skipped {r['label']}")
                for p in r["skipped"]:
                    print(f"           - {p}")
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        sys.exit(f"Nothing created: {error}")
    except (urllib.error.URLError, urllib.error.HTTPError) as error:
        sys.exit(f"ERPNext unreachable or refused: {error}")


if __name__ == "__main__":
    main()
