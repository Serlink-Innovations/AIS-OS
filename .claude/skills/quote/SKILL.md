---
name: quote
description: Use when someone asks to draft, create, or push a client quotation into ERPNext, or says "quote this client", "make the quote in ERPNext", or "regenerate the quote".
disable-model-invocation: true
argument-hint: "<client> <quote-file.json>"
bike-method-phase: 1  # Phase 1 - Training wheels. Review every draft by hand.
three-ms-attribution: |
  Adapted from The Three Ms of AI(TM) (c) 2026 Nate Herk.
---

# Quote

Create a DRAFT ERPNext Quotation from a client quote file. Input: `$ARGUMENTS` (client folder name and JSON file) or the client from the conversation. Autonomy L2: AI drafts, Kaleb reviews and submits in ERPNext.

## Rules

- Draft only. Never submit, cancel, amend, or delete. The API role "SIAIOS Sales Drafts" enforces this.
- Services only, in TTD. Hardware is a pass-through and stays off the quote.
- Serlink is not VAT registered: no taxes on the quote.
- Every sales item uses sales@serlink.tech. Company contact stays info@serlink.tech. Never show aios@.
- Client files live in `~/.serlink/proposals/`, never in the repo.

## Steps

1. Find the quote JSON: `~/.serlink/proposals/content/<client>/<file>.json`. List with `python scripts/proposal_pdf.py --client <client>`.
2. Confirm it has an `erpnext_quote` block: `party_type` (Lead or Customer), `party`, `valid_till`, `items[{item_code, qty, rate}]`, optional `pdf`. The top-level `reference` becomes the title. If missing, draft the block from the quote's services, match item codes to `references/erpnext-services.json`, and show Kaleb before saving.
3. If the quote PDF is missing or stale, regenerate: `python scripts/proposal_pdf.py <content.json>`. Check the PDF shows sales@ and the logo.
4. Dry run: `python scripts/erpnext_quotation.py --client <Client> <file>.json`. Read the checks: party exists, no duplicate title, items enabled and non-stock, rate vs price list.
5. Show Kaleb the totals and any warnings. Ask before applying. End with that question in its own paragraph.
6. On yes, add `--apply`. The guard holds this flag for his confirmation.
7. Check the read-back: docstatus 0, correct total, no taxes, PDF attached. Give him the draft URL.
8. Offer to log the draft in `decisions/log.md` only if a pricing or scope decision was made.

## Failure cases

- 403 on Quotation: the role is missing. Tell Kaleb. Do not retry.
- Unknown or hardware item: stop and fix the quote JSON.
- Duplicate title for the party: stop. The script will not create a second.
- Draft vanished in ERPNext: the API user cannot delete, so ask Kaleb before recreating. Recreating leaves orphan File records he must clear.
- ERPNext print header or footer shows the wrong email or "AIOS": Kaleb fixes it in the ERPNext UI. The API user cannot edit Company or Print Format.
- Sending the quote to the client is separate. Show a draft email first and never send it yourself.

## Close

Report the draft ID, total, valid-till date and URL. Remind Kaleb this is Bike Method Phase 1: review each draft by hand before submitting.

> *The Three Ms of AI(TM) is a trademark of Nate Herk.*
