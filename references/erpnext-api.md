# ERPNext API

Serlink's self-hosted ERPNext. Verified 2026-11-08.

## Access
- URL: `https://erp.serlink.tech` (use this, not the unencrypted LAN address)
- Versions: Frappe 16.35.0, ERPNext 16.34.1, Wiki 3.2.1
- API user: `aios@serlink.tech`, role `AIOS Read Only`
- Auth header: `Authorization: token <key>:<secret>`, with values from `.env`
- Test: `python scripts/erpnext_check.py`

## Permissions
- Read works on Lead, Opportunity, Customer, Quotation, Project, Task.
- Write and delete are denied on those doctypes.
- Read also works on Sales Invoice, Sales Order, Payment Entry, Purchase Invoice, Journal Entry, GL Entry, Account, File, Wiki Page (checked 2026-11-08).
- Write, delete, submit, and cancel are denied on Sales Invoice, Sales Order, Account, and File. Payment Entry, Purchase Invoice, Journal Entry, GL Entry, and Wiki Page had no records to test against on 2026-11-08.

- Exception (granted by Kaleb 2026-11-11): Read, Write and Create on Email Template. No Delete. Everything else stays read-only.
- Exception (granted by Kaleb 2026-11-12): Read, Write and Create on Item and Item Price, Read on Price List, for `scripts/erpnext_price_list.py`. No Delete. Company and tax templates are still denied.
- Send requests with a `User-Agent` header (for example `serlink-aios/1.0`). Cloudflare blocks Python's default agent with error 1010.

## Common queries
- Current user: `GET /api/method/frappe.auth.get_logged_user`
- Count: `GET /api/method/frappe.client.get_count?doctype=Lead`
- List: `GET /api/method/frappe.client.get_list?doctype=Lead&fields=["name","status"]&limit_page_length=100`
- Check permission: `GET /api/method/frappe.client.has_permission?doctype=Lead&docname=<name>&perm_type=write`

## Gotchas
- Requesting a field that doesn't exist fails the whole list with HTTP 417. A Lead list naming several fields failed this way, while `fields=["*"]` worked and showed no `source` value on any lead.
