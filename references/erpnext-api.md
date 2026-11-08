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
- Sales Invoice returned HTTP 403 on 2026-11-08, so revenue is not yet readable.

## Common queries
- Current user: `GET /api/method/frappe.auth.get_logged_user`
- Count: `GET /api/method/frappe.client.get_count?doctype=Lead`
- List: `GET /api/method/frappe.client.get_list?doctype=Lead&fields=["name","status"]&limit_page_length=100`
- Check permission: `GET /api/method/frappe.client.has_permission?doctype=Lead&docname=<name>&perm_type=write`

## Gotchas
- Requesting a field that doesn't exist fails the whole list with HTTP 417. A Lead list naming several fields failed this way, while `fields=["*"]` worked and showed no `source` value on any lead.
