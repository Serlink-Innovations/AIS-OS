"""Create a DRAFT ERPNext Quotation from a quote JSON in a client's content folder.

Usage:
  python scripts/erpnext_quotation.py --client <client> <file.json>            # dry run
  python scripts/erpnext_quotation.py --client <client> <file.json> --apply    # create the draft

Reads ~/.serlink/proposals/content/<client>/<file.json>. The file needs an "erpnext_quote" block
(the PDF generator ignores it):

  "erpnext_quote": {
    "party_type": "Lead",                     # or "Customer"
    "party": "CRM-LEAD-2026-00019",
    "valid_till": "2026-12-18",
    "items": [{"item_code": "SRLK-IT-FIT-BURNIN", "qty": 1, "rate": 2000}],
    "pdf": "2026-12-11-syleng-quotation-options.pdf"     # optional, from documents/<client>/
  }

The draft is titled with the document's "reference" (for example SER-Q-SYLENG-2026-03).

Rules:
  - Dry run by default. Never submits, cancels, amends or deletes.
  - Serlink services only: every item must already exist in ERPNext, be a non-stock item in
    the Services group, and be enabled. Hardware is a pass-through and never goes on the quote.
  - TTD, no taxes (Serlink is not VAT registered).
  - Refuses to create a second quotation with the same title for the same party.
  - If a rate differs from the price list, it is flagged in the plan (the quote's rate wins).
Needs read on Lead, Customer, Item, Item Price, and create/read on Quotation and File.
"""
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import date
from pathlib import Path

from erpnext_check import ENV_PATH, load_env
from erpnext_price_list import Client

ROOT = Path.home() / ".serlink" / "proposals"
CONTENT, DOCUMENTS = ROOT / "content", ROOT / "documents"
CLIENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9\-]*")
FILE = re.compile(r"[\w\-.]+\.json")
PDF = re.compile(r"[\w\-.]+\.pdf")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
COMPANY = "Serlink Innovations Limited"
CURRENCY, PRICE_LIST, ITEM_GROUP = "TTD", "Standard Selling", "Services"
PARTIES = {"Lead": ("Lead", "lead_name"), "Customer": ("Customer", "customer_name")}
BLOCK_KEYS = {"party_type", "party", "valid_till", "items", "pdf"}


def money(n):
    return f"{n:,.2f}"


def validate(path, client):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        sys.exit(f"Cannot read {path}: {error}")
    block = data.get("erpnext_quote") if isinstance(data, dict) else None
    if not isinstance(block, dict):
        sys.exit('The JSON has no "erpnext_quote" block. See the usage at the top of this script.')
    title = data.get("reference")
    problems = []
    if not isinstance(title, str) or not title.strip():
        problems.append('top-level "reference" must be text (it becomes the quotation title)')
    extra = set(block) - BLOCK_KEYS
    if extra:
        problems.append(f"unknown keys {sorted(extra)}")
    if block.get("party_type") not in PARTIES:
        problems.append('"party_type" must be Lead or Customer')
    if not isinstance(block.get("party"), str) or not block["party"].strip():
        problems.append('"party" must be the Lead or Customer ID')
    vt = block.get("valid_till")
    if not isinstance(vt, str) or not DATE.fullmatch(vt):
        problems.append('"valid_till" must look like 2026-12-18')
    else:
        try:
            if date.fromisoformat(vt) < date.today():
                problems.append(f'"valid_till" {vt} is in the past')
        except ValueError:
            problems.append(f'"valid_till" {vt} is not a real date')
    pdf = block.get("pdf")
    if pdf is not None and (not isinstance(pdf, str) or not PDF.fullmatch(pdf)):
        problems.append('"pdf" must be just a file name ending in .pdf')
    items = block.get("items")
    if not isinstance(items, list) or not items:
        problems.append('"items" must be a non-empty list')
        items = []
    seen = set()
    for i, it in enumerate(items, 1):
        label = f"item {i}"
        if not isinstance(it, dict) or set(it) != {"item_code", "qty", "rate"}:
            problems.append(f'{label}: needs exactly "item_code", "qty", "rate"')
            continue
        label += f" ({it['item_code']})"
        if not isinstance(it["item_code"], str) or not it["item_code"].strip():
            problems.append(f"{label}: item_code must be text")
        elif it["item_code"] in seen:
            problems.append(f"{label}: listed twice (combine into one line)")
        seen.add(it["item_code"])
        for key in ("qty", "rate"):
            v = it[key]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0 or (key == "qty" and v <= 0):
                problems.append(f"{label}: {key} must be a positive number" if key == "qty"
                                else f"{label}: rate must be a number, 0 or more")
    if problems:
        sys.exit("Fix the JSON first, nothing was sent:\n  " + "\n  ".join(problems))
    pdf_path = None
    if pdf:
        pdf_path = DOCUMENTS / client / pdf
        if not pdf_path.is_file():
            sys.exit(f"PDF not found: {pdf_path}. Generate it with proposal_pdf.py first.")
    return title.strip(), block, pdf_path


def upload(base, auth, doctype, name, pdf_path):
    """Attach a file to a document (private). Returns the File name."""
    boundary = uuid.uuid4().hex
    parts = []
    for key, value in (("doctype", doctype), ("docname", name), ("file_name", pdf_path.name), ("is_private", "1")):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode())
    parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{pdf_path.name}"\r\n'
                  "Content-Type: application/pdf\r\n\r\n").encode() + pdf_path.read_bytes() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    request = urllib.request.Request(
        f"{base}/api/method/upload_file", data=b"".join(parts), method="POST",
        headers={"Authorization": auth, "Accept": "application/json", "User-Agent": "serlink-aios/1.0",
                 "Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)["message"]["name"]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    argv = sys.argv[1:]
    if "--client" not in argv:
        sys.exit(__doc__)
    i = argv.index("--client")
    client = argv[i + 1] if i + 1 < len(argv) else ""
    argv = argv[:i] + argv[i + 2:]
    flags = [a for a in argv if a.startswith("--")]
    args = [a for a in argv if not a.startswith("--")]
    unknown = [f for f in flags if f != "--apply"]
    if not CLIENT.fullmatch(client) or len(args) != 1 or unknown:
        sys.exit((f"Unknown option(s): {' '.join(unknown)}\n\n" if unknown else "") + __doc__)
    if not FILE.fullmatch(args[0]) or args[0].startswith("."):
        sys.exit("Give just the file name, e.g. 2026-12-11-syleng-quotation-options.json")
    apply = "--apply" in flags

    title, block, pdf_path = validate(CONTENT / client / args[0], client)
    env = load_env(ENV_PATH)
    base = env.get("ERPNEXT_URL", "").rstrip("/")
    if not (base and env.get("ERPNEXT_API_KEY") and env.get("ERPNEXT_API_SECRET")):
        sys.exit("Missing ERPNEXT_URL, ERPNEXT_API_KEY, or ERPNEXT_API_SECRET in .env")
    auth = f"token {env['ERPNEXT_API_KEY']}:{env['ERPNEXT_API_SECRET']}"
    erp = Client(base, auth)

    refusals, lines = [], []
    try:
        doctype, label_field = PARTIES[block["party_type"]]
        party = erp.find(doctype, [["name", "=", block["party"]]], json.dumps(["name", label_field]))
        if not party:
            refusals.append(f"{block['party_type']} {block['party']} not found in ERPNext")
        existing = erp.find("Quotation", [["title", "=", title], ["party_name", "=", block["party"]]],
                            '["name","docstatus"]')
        if existing:
            refusals.append(f"a quotation titled {title} already exists for {block['party']}: "
                            f"{existing[0]['name']} (docstatus {existing[0]['docstatus']}). Not creating a second one")
        for it in block["items"]:
            code = it["item_code"]
            found = erp.find("Item", [["name", "=", code]],
                             '["name","item_name","item_group","is_stock_item","disabled","stock_uom"]')
            if not found:
                refusals.append(f"{code}: not in ERPNext. Add it to references/erpnext-services.json and run erpnext_price_list.py")
                continue
            f = found[0]
            if f["disabled"] or f["is_stock_item"] or f["item_group"] != ITEM_GROUP:
                refusals.append(f"{code}: only enabled non-stock {ITEM_GROUP} items are allowed "
                                "(hardware is a pass-through and stays off the quote)")
                continue
            price = erp.find("Item Price", [["item_code", "=", code], ["price_list", "=", PRICE_LIST]],
                             '["price_list_rate"]')
            listed = price[0]["price_list_rate"] if price else None
            lines.append((it, f, listed))
    except (urllib.error.HTTPError, urllib.error.URLError, OSError) as error:
        detail = error.read().decode(errors="replace")[:200] if isinstance(error, urllib.error.HTTPError) else ""
        sys.exit(f"Cannot read from ERPNext: {error} {detail}")

    total = sum(it["qty"] * it["rate"] for it, _, _ in lines)
    print("APPLYING" if apply else "DRY RUN (pass --apply to create the draft)")
    print(f"  {title}  ->  {block['party_type']} {block['party']}"
          + (f" ({party[0][label_field]})" if party else "") + f", valid till {block['valid_till']}")
    for it, f, listed in lines:
        note = ""
        if listed is None:
            note = "  (no price list rate)"
        elif listed != it["rate"]:
            note = f"  (price list says {money(listed)}, quote rate wins)"
        print(f"  {it['item_code']:26} {it['qty']:>6g} x {money(it['rate']):>11} = {money(it['qty'] * it['rate']):>12}{note}")
    print(f"  total {CURRENCY} {money(total)}, no taxes")
    print("  PDF: " + (pdf_path.name if pdf_path else "none"))
    for r in refusals:
        print(f"  REFUSED: {r}")
    if refusals:
        sys.exit("Nothing created. Fix the refusals above.")
    if not apply:
        return

    doc = {
        "doctype": "Quotation", "quotation_to": block["party_type"], "party_name": block["party"],
        "title": title, "company": COMPANY, "currency": CURRENCY, "selling_price_list": PRICE_LIST,
        "price_list_currency": CURRENCY, "plc_conversion_rate": 1, "conversion_rate": 1,
        "order_type": "Sales", "transaction_date": date.today().isoformat(), "valid_till": block["valid_till"],
        "docstatus": 0,
        "items": [{"item_code": it["item_code"], "item_name": f["item_name"], "qty": it["qty"],
                   "rate": it["rate"], "uom": f["stock_uom"], "conversion_factor": 1}
                  for it, f, _ in lines],
    }
    try:
        created = erp.insert("Quotation", doc)
    except urllib.error.HTTPError as error:
        sys.exit(f"ERPNext refused the draft: HTTP {error.code} {error.read().decode(errors='replace')[:400]}")
    except (urllib.error.URLError, OSError) as error:
        sys.exit(f"Could not confirm the draft was created: {error}. Check ERPNext before re-running.")
    name = created["name"]
    print(f"  created draft {name}")
    try:
        back = erp.find("Quotation", [["name", "=", name]], '["docstatus","grand_total","total_taxes_and_charges"]')[0]
        if back["docstatus"] != 0:
            print(f"  warning: {name} is not a draft (docstatus {back['docstatus']}). Check it in ERPNext.")
        if abs(back["grand_total"] - total) > 0.005 or back["total_taxes_and_charges"]:
            print(f"  warning: ERPNext shows grand total {money(back['grand_total'])} with taxes "
                  f"{money(back['total_taxes_and_charges'])}; expected {money(total)} with none. Check it before submitting.")
        else:
            print(f"  verified: grand total {CURRENCY} {money(back['grand_total'])}, no taxes, draft")
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, IndexError) as error:
        print(f"  warning: created, but could not read it back: {error}")
    if pdf_path:
        try:
            print(f"  attached {pdf_path.name} (File {upload(base, auth, 'Quotation', name, pdf_path)})")
        except (urllib.error.HTTPError, urllib.error.URLError, OSError, KeyError) as error:
            print(f"  warning: draft {name} exists but the PDF did not attach: {error}. Attach it by hand.")
    print(f"  Open {base}/app/quotation/{urllib.parse.quote(name)} to review and submit. This script never submits.")


if __name__ == "__main__":
    main()
