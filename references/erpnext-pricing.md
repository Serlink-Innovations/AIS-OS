# ERPNext Pricing

Source of truth for pricing in proposals. Decisions behind these numbers are in `decisions/log.md`.

## Current prices (TTD, no VAT added)

The item list lives in `references/erpnext-services.json` and loads into ERPNext's Standard Selling price list with `python scripts/erpnext_price_list.py` (dry run, then `--apply`).

**Setup packages**
- Starter: TTD 5,000. Founding price for the first 5 clients, then TTD 6,500. Scope limits are in `decisions/log.md` (2026-11-08).
- Growth: from TTD 12,000 (up to 15). Up to 15 users, stock, buying and selling, plus POS or HR, 8 hours of training, 5 print formats, 1 custom report, 60 days of support.
- Business: from TTD 25,000, quoted. Multi-company, manufacturing, payroll, integrations.

**Add-ons**
- Consulting and customisation: TTD 250 per hour.
- Extra training: TTD 300 per hour.
- Custom report: TTD 750 to 1,500.
- Extra print format: TTD 400.
- T&T payroll setup (NIS, PAYE, Health Surcharge): TTD 2,500.

**Monthly support plans (cloud or local)**
- Care: TTD 400. 2 hours, reply within 2 business days.
- Standard: TTD 900. 5 hours, next business day.
- Priority: TTD 1,750. 10 hours, same business day.
- Unused hours do not roll over.

**Hosting**
- Cloud hosting: TTD 650 per month (TTD 7,800 per year) for new proposals. RRINC LTD keeps TTD 600 for its first 12 months.
- Legacy items stay active in ERPNext: `SRLK-ERP-SETUP` (TTD 5,000) and `SRLK-ERP-MTHLY-MAINT` (TTD 600). Use them for RRINC LTD's quotation and invoices. New clients get the `SRLK-ERP-*` items in `references/erpnext-services.json`.
- Local hosting: no monthly hosting fee. Pair it with a support plan.

**Terms**
- Payment: 50% to start, 50% at go-live (trial terms, review after 2 or 3 clients).
- VAT: Serlink is not VAT registered (confirmed by Kaleb 2026-12-11; below the TTD 600,000 threshold). Do not add VAT to quotes or invoices. Track rolling 12-month sales and revisit when they near the threshold.

## Website prices (approved 2026-12-11)

Based on a first market check, not firm quotes: cheapest local vendor from TTD 2,500 (vendor marketing), agency custom work TTD 25,000 and up (unsourced estimate). Named competitors publish no prices. Items `SRLK-WEB-*` in `references/erpnext-services.json`.
- Starter: from TTD 3,500. 1 template, up to 5 pages.
- Business: from TTD 7,500. Extra pages, WiPay or booking, search setup.
- Custom or Shop: from TTD 15,000, quoted.
- Care plan: TTD 150 per month or TTD 1,500 per year.

## US prices (reference only, not loaded into ERPNext)

For when Serlink registers in the US. Starter USD 2,000, Growth USD 4,500, Business from USD 8,000, USD 75 per hour, hosting USD 120 per month. US ERPNext partners charge USD 2,000 to 6,000 for starter packages and USD 100 to 250 per hour (market check 2026-11-12).

## Before every proposal with cloud hosting

1. Run `python scripts/hosting_price.py`. It pulls the live USD to TTD rate and checks the price against the server cost in `references/hosting-costs.json`.
2. If it says REVIEW, decide whether to raise the price for new proposals. Log the change in `decisions/log.md`, and update `client_price_ttd_per_month` in the JSON.
3. If the server price changed, update `server_usd_per_month` and `last_checked` in the JSON first.
4. Use the price from step 2 in the client-facing block below.

## Client-facing hosting block

Paste this into the Investment section. Fill in `{price}` and `{annual}` from the current price. Never show server cost or margin to clients.

> **Cloud hosting (recommended): TTD {price} per month (TTD {annual} per year).** This covers:
> - A cloud server to run your system
> - Automatic backups of your data
> - ERPNext and security updates
> - Monitoring, so issues are caught early
>
> You don't need to buy a computer or handle backups yourself, and you can use the system from the store, home, or your phone.
>
> Hosting is priced off server costs billed in US dollars. The monthly price is fixed for the first 12 months and then reviewed once a year, with at least 30 days' notice of any change.

> **Local hosting: no monthly hosting fee.** The system runs on a dedicated PC at your location, bought by you. It only works on-site, and ongoing updates and backups are covered by a separate maintenance plan.

## Making the proposal PDF

1. Copy the last proposal's content file (for example `~/.serlink/proposals/content/rrinc/rrinc-erpnext-proposal.json`) to `~/.serlink/proposals/content/<client>/`. Generated PDFs go to `~/.serlink/proposals/documents/<client>/`. Client files stay out of this repo because the remote is public.
2. Update the client details, what we heard, scope, timeline, demo access and the investment (prices from this file, after the hosting check).
3. Run `python scripts/proposal_pdf.py --client <client> --doc <file>` (no `.json`). The PDF lands in `~/.serlink/proposals/documents/<client>/`. Use `--out` only to pick a different file name.
4. Demo access: show the address, the contact login and the job-role logins. The password row must say "Sent separately by email". The script refuses to build if a password row has a value. Send the password by email only.
5. Kaleb reviews the PDF before it goes to the client.

## How the hosting price is built (internal only)

- Server: USD 48 to 62 per month (Vultr Miami first choice, DigitalOcean fallback).
- Converted at the live USD to TTD rate plus a 2% buffer for bank and card fees.
- Split across the clients sharing that server.
- Minimum margin: 30% of the client price (confirmed by Kaleb 2026-11-11).
- Until a second client shares the server, use a server at the low end (about USD 48). At USD 62 with one client, the margin drops to about 28.6%.
- Margin grows as more small clients share one server.
