# ERPNext Pricing

Source of truth for pricing in proposals. Decisions behind these numbers are in `decisions/log.md`.

## Current prices

- Setup: TTD 5,000 one-time. Entry scope limits are in `decisions/log.md` (2026-11-08).
- Payment terms: 50% to start, 50% at go-live (trial terms, review after 2 or 3 clients).
- Cloud hosting: TTD 600 per month (TTD 7,200 per year).
- Local hosting: no monthly hosting fee. Maintenance is a separate plan.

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

1. Copy the last proposal's content file (for example `~/.serlink/proposals/rrinc/rrinc-erpnext-proposal.json`) to `~/.serlink/proposals/<client>/`. Client files stay out of this repo because the remote is public.
2. Update the client details, what we heard, scope, timeline, demo access and the investment (prices from this file, after the hosting check).
3. Run `python scripts/proposal_pdf.py ~/.serlink/proposals/<client>/<file>.json --out ~/.serlink/proposals/<client>/<Client>-ERPNext-Proposal.pdf`.
4. Demo access: show the address, the contact login and the job-role logins. The password row must say "Sent separately by email". The script refuses to build if a password row has a value. Send the password by email only.
5. Kaleb reviews the PDF before it goes to the client.

## How the hosting price is built (internal only)

- Server: USD 48 to 62 per month (Vultr Miami first choice, DigitalOcean fallback).
- Converted at the live USD to TTD rate plus a 2% buffer for bank and card fees.
- Split across the clients sharing that server.
- Minimum margin: 30% of the client price (confirmed by Kaleb 2026-11-11).
- Until a second client shares the server, use a server at the low end (about USD 48). At USD 62 with one client, the margin drops to about 28.6%.
- Margin grows as more small clients share one server.
