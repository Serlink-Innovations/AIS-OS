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
- Wiki (Frappe Wiki 3.2.1): pages are `Wiki Document` records (markdown in `content`, tree via `parent_wiki_document`, space `l5ak13k43c` route `docs`). Edits are versioned through `Wiki Change Request` (base/head `Wiki Revision`, items in `Wiki Revision Item` with `doc_key`/`parent_key`, content in `Wiki Content Blob`; statuses Draft, In Review, Changes Requested, Approved, Rejected, Merged, Archived). The API user can read Wiki Document and create Change Requests (and write the ones it owns), but not write Wiki Document directly. Change-request API (checked against Wiki v3.2.1 source 2026-11-28), all POST to `/api/method/wiki.frappe_wiki.doctype.wiki_change_request.wiki_change_request.<method>`: `list_change_requests(wiki_space, status)`, `create_change_request(wiki_space, title, description)`, `get_cr_tree(name)`, `create_cr_page(name, parent_key, title, slug, is_group, is_published, content)`, `update_cr_page(name, doc_key, fields)`, `move_cr_page(name, doc_key, new_parent_key)`, `submit_change_request(name)`, `archive_change_request(name)`. Approve and merge are left to Kaleb. `scripts/wiki_sop.py --all` publishes SOPs from `references/sops/` this way into the "standard-operating-procedures" space (`p9nuivumh4`): parent page "SOP-<DEPT>-<NN>: Title" (header, PURPOSE, SCOPE, core sections, parts list, DOCUMENT CONTROL) with part pages "SOP-<DEPT>-<NN>.n: Title" under it, ordered by ID. Old IDs listed in `replaces` are matched and renamed. `reorder_cr_children(name, parent_key, ordered_doc_keys)` and `delete_cr_page(name, doc_key)` are also used. `--retire-from Wiki` removes the old SOPs group from the Wiki space. Spaces with Roles rows are only visible to those roles.
- SOP-BD-001 also exists as a Quality Procedure (HTML in custom field `custom_procedure_text`).
- Lead (checked 2026-12-01): Read and Create allowed; Write and Delete denied. New Leads are only created through `scripts/erpnext_lead.py` (CLI, dry run by default) or SIAIOS `lead_create` (confirmation gate). Lead Source, Industry Type and Territory are not readable, so those link values are validated by ERPNext on insert.
- Send requests with a `User-Agent` header (for example `serlink-aios/1.0`). Cloudflare blocks Python's default agent with error 1010.

## Common queries
- Current user: `GET /api/method/frappe.auth.get_logged_user`
- Count: `GET /api/method/frappe.client.get_count?doctype=Lead`
- List: `GET /api/method/frappe.client.get_list?doctype=Lead&fields=["name","status"]&limit_page_length=100`
- Check permission: `GET /api/method/frappe.client.has_permission?doctype=Lead&docname=<name>&perm_type=write`

## Gotchas
- Requesting a field that doesn't exist fails the whole list with HTTP 417. A Lead list naming several fields failed this way, while `fields=["*"]` worked and showed no `source` value on any lead.
