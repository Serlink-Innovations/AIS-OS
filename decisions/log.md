# Decisions Log

Append-only record of meaningful decisions and why they were made. `/level-up` Phase 2 (Method interview) writes scoped automation specs here. You can also append manually whenever you decide something worth remembering.

**Format per entry:**

```
## YYYY-MM-DD — Short title

**Decision:** what was decided.

**Why:** the reasoning, constraints, and what would change your mind.

**Alternatives considered:** what else was on the table.

**Owner:** who's accountable.
```

Keep it terse. Future-you will thank present-you for capturing the *why*, not just the *what*.

---

## 2026-09-06 - Audit evidence and routing maintenance

**Decision:** Ship audit rubric v2 and a small /link skill. Audit scores working evidence across the Four Cs, checks operating-manual routing and freshness, and passes one concrete gap into /level-up. A selected repair can improve an existing workflow instead of creating another skill.

**Why:** File counts, configured keys, named rituals, and recent edits do not prove an operational AIOS. Source findability and freshness need explicit checks.

**Alternatives considered:** Keeping presence-based scoring or requiring a hot cache. Neither reliably establishes retrieval quality or successful execution.

## 2026-09-06 - Portable skills and automatic audit history

**Decision:** Ship all four skills for Claude Code and Codex, with bundled resources, matching operating manuals, and a script for regenerating Codex copies. Audit reports are saved automatically, preserve previous runs, and track findings across comparable inspections.

**Why:** Students need the same shared guidance when switching assistants and evidence of actual improvements over time. Intentional runtime adaptations, unknown verification, and confirmed defects are reported separately.

## 2026-09-06 - Portable 3D Brain skill

**Decision:** Add `/3d-brain` for Claude Code and Codex. Ask for a name and categories, map selected local folders, and scaffold a bundled, configurable application with spherical placement, Cinema, and interactive growth replay.

**Why:** Shipping the working renderer preserves the intended appearance and interactions across AIOS installations. A prose-only prompt would produce inconsistent recreations. User config and graph data remain local; the public package includes only code, documentation, dependency notices, and fictional test inputs.

## 2026-09-06 - Add ongoing context interviews

**Decision:** Adapt Herk-2's grill-me skill for the student kit and ship matching Claude/Codex packages. Save every answer to brainstorms/, preserve resumable Q&A history, and update canonical context only with confirmed facts during requested context-building sessions.

**Why:** Onboarding is an initial snapshot. Ongoing interviews capture changing priorities, decisions, and preferences while keeping tentative ideas distinct from current business facts.

## 2026-11-08 - Domégen counts toward the 10-client goal

**Decision:** Count Domégen Gifts, Balloons, and Perfume as client 1 of 10.

**Why:** It is a real customer as well as a business partner. Kaleb's call.

**Alternatives considered:** Counting only new clients won after the goal started, which would have left the count at 0.

**Owner:** Kaleb

## 2026-11-08 - Google Calendar as the calendar hub

**Decision:** Connect the AIOS to the business Google account only. Share the personal Google calendar into it and bring Zoho Calendar in through Zoho sync, or a private iCal feed if sync is unavailable.

**Why:** Claude's built-in Google connector appears to support one Google login, and shared calendars are visible through that login. No third-party service needs access to the calendars.

**Alternatives considered:** A third-party or local multi-account connector, which adds setup and another party with calendar access.

**Owner:** Kaleb

## 2026-11-08 - All connections use APIs, not MCPs

**Decision:** Replace MCP connectors with direct API access. Google Calendar moves to a read-only OAuth script. The business Google account stays the calendar hub. This replaces only the connector part of the Google Calendar decision above.

**Why:** Kaleb's call.

**Alternatives considered:** Keeping Google Calendar on the claude.ai connector as an exception.

**Owner:** Kaleb

## 2026-11-08 - Keep Google Calendar on MCP for now

**Decision:** Use the claude.ai Google Calendar connector for now. Park the read-only API script and its setup guide until the move to APIs is picked back up. This pauses the API-only decision above.

**Why:** Kaleb's call.

**Alternatives considered:** Finishing the Google Cloud OAuth setup now.

**Owner:** Kaleb

## 2026-11-08 - Use only the business Google Calendar for now

**Decision:** Use the business Google Calendar as the only connected calendar for now. Personal Google and Zoho Calendar are not feeding in yet.

**Why:** Kaleb's call.

**Alternatives considered:** Fixing the personal Google and Zoho calendar shares first.

**Owner:** Kaleb

## 2026-11-08 - Basic ERPNext entry offer from TTD 5,000 after a demo

**Decision:** Basic ERPNext starts at TTD 5,000, quoted after the customer tries a demo. It covers 1 company and up to 5 users, migration of customers, items, and opening balances from the Serlink template, up to 4 hours of training, up to 2 print formats and 5 custom fields, and 30 days of basic support after go-live. Hosting and upkeep are billed monthly. Custom reports, custom dashboards, integrations, and anything above the limits are paid add-ons. Full scope is in the Notion Playbook.

**Why:** A fixed-scope entry offer lets a yes close quickly before the 2026-12-12 client deadline. Limits keep the starting price from turning into a full implementation.

**Alternatives considered:** The same scope with no limits, which left migration, customisation, and training open-ended.

**Owner:** Kaleb

## 2026-11-08 - TTD 5,000 covers one-time hosting setup

**Decision:** The basic ERPNext price covers one-time hosting setup. If the system is not hosted locally, tell the client about the recurring hosting cost before they sign. This replaces the "hosting and upkeep are billed monthly" line in the entry offer decision above.

**Why:** Kaleb's call. Local hosting has no recurring hosting bill, and cloud clients should know the ongoing cost up front.

**Alternatives considered:** Billing hosting and upkeep monthly for every client.

**Owner:** Kaleb

## 2026-11-08 - Recurring ERPNext hosting and maintenance terms

**Decision:** Cloud hosting is TTD 600 per month for hosting, backups, updates, and monitoring. On-premise maintenance is a separate plan or contract, outside the TTD 5,000. Vultr Miami is the first choice for cloud servers, with DigitalOcean as the fallback, subject to a speed test from Trinidad and confirming Vultr's price.

**Why:** TTD 600 covers a server at about USD 48 to 62 per month and leaves margin, which grows as small clients share a server.

**Alternatives considered:** Linode, Hetzner, and Frappe Cloud. Frappe Cloud remains an option for the smallest clients.

**Owner:** Kaleb

## 2026-11-09 - ERPNext setup payment terms: 50% upfront, 50% at go-live (trial)

**Decision:** ERPNext setup is billed 50% upfront and 50% at go-live. For the TTD 5,000 entry offer, that is TTD 2,500 to start and TTD 2,500 at go-live. These terms are a trial. Review them after the first 2 or 3 clients.

**Why:** Kaleb wants to see how these terms work in practice. First used in the RRINC LTD proposal.

**Alternatives considered:** None recorded.

**Owner:** Kaleb

## 2026-11-11 - Cloud hosting breakdown in every proposal, with yearly price review

**Decision:** Every proposal that offers cloud hosting shows the monthly and yearly price and what the price covers (server, backups, updates, monitoring), using the block in `references/erpnext-pricing.md`. Server cost and margin are never shown to clients. The price is fixed for the first 12 months, then reviewed once a year with 30 days' notice. Before each proposal, run `scripts/hosting_price.py` to check the price against the live USD to TTD rate and current server cost.

**Why:** Kaleb wants the breakdown in proposals and the price to stay accurate as server costs and exchange rates change. A yearly review protects the margin without surprising clients mid-year.

**Alternatives considered:** A fixed price with no review clause. A price linked directly to the exchange rate each month, which would be harder for clients to budget for.

**Owner:** Kaleb

## 2026-11-11 - ERPNext v16 is the default version for new deployments

**Decision:** New client deployments use the toolkit's `v16` profile (Frappe/ERPNext v16). `v15` stays available only by exception. `scripts/deploy_config.py` defaults to v16, and so does the Notion Client Deployments database.

**Why:** Kaleb's call: v16 is the main version moving forward. The toolkit marks v16 as "supported, not field-tested", so the first v16 client deployment needs a full staging run (dry run, install, verify) before go-live.

**Alternatives considered:** Staying on v15, the toolkit's own default.

**Owner:** Kaleb

## 2026-11-11 - Real client data allowed in demos, with consent and limits

**Decision:** Clients may test demos with their own data. Products, suppliers and business customers can be used freely. Individual customers only if those people have agreed, or with made-up names. Names and contact details only, and never ID numbers, bank or card details, or other sensitive information. Unused role logins are disabled and login lockout is turned on. Demos are deleted at expiry and never moved into a live system. Proposals state where cloud hosting stores data (United States, Miami), and that local hosting keeps data in T&T.

**Why:** Kaleb's call, so clients can test with real workflows. Section 6 of the Data Protection Act (the General Privacy Principles) is in force and applies to anyone storing another person's personal information, including Serlink. Details are in `references/data-protection-tt.md`.

**Alternatives considered:** Sample data only, which is safer but a weaker trial. Allowing real data without conditions, which breaks the consent and safeguard principles.

**Owner:** Kaleb

## 2026-11-12 - ERPNext price list with three packages, add-ons and support plans

**Decision:** Price ERPNext as three setup packages (Starter TTD 5,000 founding price for the first 5 clients then TTD 6,500, Growth from TTD 12,000, Business from TTD 25,000), add-ons (TTD 250 per hour, training TTD 300 per hour, custom report TTD 750 to 1,500, print format TTD 400, T&T payroll TTD 2,500) and monthly support plans (Care TTD 400, Standard TTD 900, Priority TTD 1,750). New cloud hosting proposals are TTD 650 per month. RRINC LTD keeps TTD 600 for its first 12 months. All prices are before VAT. The catalog is in `references/erpnext-services.json` and loads into ERPNext's Standard Selling price list.

**Why:** A market check on 2026-11-12 found no published ERPNext prices in T&T. US partners charge USD 2,000 to 6,000 for starter packages and USD 100 to 250 per hour. With the toolkit, a Starter setup takes 1 or 2 weekend days, so TTD 5,000 is about TTD 310 to 625 per hour and still pays. Hosting at TTD 600 fell to a 28.5% margin on a USD 62 server, below the 30% floor. One package left no next step and no prices for out-of-scope work or ongoing support.

**Alternatives considered:** Keeping the single TTD 5,000 package and quoting everything else by hand. A USD price list in ERPNext now, which is parked until a US registration is decided (US reference prices are in `references/erpnext-pricing.md`).

**Owner:** Kaleb

## 2026-11-15 - ERPNext stays the main goal; websites are a side project

**Decision:** ERPNext remains the company's main focus and the target for the 10-client goal. Small-business websites run as a lean side project while waiting to close the first ERPNext client. Start with TT food vendors and restaurants on one reusable Food & Menu template, plus one demo. The project lives outside the AIOS at `Business Software/serlink-sites`, with its own repo. US niches are parked, except Caribbean businesses abroad reached through Kaleb's network.

**Why:** Kaleb's call. A review of the Website Niches Guide on 2026-11-15 found real need in T&T (many small firms run only on social media, and the USD shortage favours a local provider billing in TTD). Plain brochure sites in the US are being undercut by AI site builders. Food, shop and salon sites can lead into ERPNext later (POS, inventory, orders).

**Alternatives considered:** Following the guide's full 30-day plan in both markets, which would compete with ERPNext for time before the 2026-12-12 deadline. Counting website clients toward the 10, which was not chosen for now.

**Owner:** Kaleb

## 2026-11-25 - Pass on SYLENG HPE server RFQ as prime supplier

**Decision:** Don't bid as prime supplier on Sylvester Engineering Ltd.'s HPE server replacement RFQ (Rev. 0, issued 2026-10-29). Reply to decline the hardware supply, offer migration and support services to whoever supplies it, and position ERPNext for projects and job costing. Bid only if SYLENG confirms the deadline is still open and an HPE authorised partner agrees within 2 days to supply the hardware and Care Pack. Service delivery guides are in Claude Docs ("Server Migration Service Guides").

**Why:** Section 9 of the RFQ needs an HPE authorised partner and 5-year on-site support in T&T, and no local HPE partner is confirmed yet (PBS Technologies is the best lead). The full scope likely costs USD 14 to 20k against a USD 8 to 10k budget. AD and file migration carries high liability. The work pulls time from 16 uncontacted ERPNext leads before the 2026-12-12 deadline.

**Alternatives considered:** Bidding prime through a reseller partnership. Going quiet, which loses the relationship.

**Owner:** Kaleb

## 2026-11-29 - Business email moves from Zoho to Cloudflare Email Routing + Gmail + Brevo

**Decision:** Receive @serlink.tech mail through Cloudflare Email Routing, forwarded to Kaleb's Gmail. Send as @serlink.tech from Gmail "Send mail as" using Brevo's free SMTP relay. Setup steps and status are in `context/email-setup.md`.

**Why:** Save the cost of a paid Zoho Mail plan. Cloudflare Email Routing only forwards (no mailbox, no sending SMTP), so it needs Gmail as the inbox and Brevo for sending.

**Alternatives considered:** Zoho Mail Forever Free plan (one real mailbox, web and app only, no Cloudflare routing needed). Staying on paid Zoho.

**Owner:** Kaleb

## 2026-12-02 - SYLENG: send an alternative offer with a hardware partner instead of a flat decline

**Decision:** Change the 2026-11-25 decision. Don't send a flat decline to the Sylvester Engineering (SYLENG) HPE server RFQ. Send an alternative offer that names the departures from the RFQ:
- A partner business supplies the hardware. The client pays it directly and it handles import and returns.
- Serlink delivers the services: installation, migration, testing, documentation, and 5-year local support.
- The offer states openly that Serlink works with a partner, and that neither business is an HPE authorised partner (RFQ Section 9).
- The supply cost quotation (Option 1, HPE parts) is in the client's content folder, outside this repo.
- Indicative Serlink labour is TTD 12,000 to 15,000 fixed, plus a support retainer of TTD 900 to 1,200 a month.

**Why:**
- There is no local HPE reseller.
- A partner that already imports from US suppliers covers sourcing and logistics, and keeps the hardware cash and warranty risk off Serlink's books.
- Serlink earns its margin on services.
- Explaining the costed findings, including that the full spec is about twice the client's budget, keeps the relationship better than a flat no.

**Alternatives considered:**
- Flat decline, offering services only (the 2026-11-25 plan).
- Serlink resells the hardware at a 15% margin, with deposits.
- Bidding as a compliant prime supplier, which isn't possible without an HPE authorised partner.

**Owner:** Kaleb

## 2026-12-10 - December focus: RRINC and SYLENG only; other outreach paused to January

**Decision:** For the rest of December 2026, sales effort goes only to closing RRINC LTD (ERPNext) and SYLENG (server replacement). Outreach to the other 19 uncontacted ERPNext leads restarts on Mon 2027-01-04. The lead records in ERPNext are left as they are.

**Why:** Two days remain to the 2026-12-12 goal date. Two warm deals are more likely to close than cold calls. The ERPNext pipeline showed TTD 0 invoiced in the last 12 months and the one open deal stale for 31 days.

**Alternatives considered:** Working the daily call list alongside both deals.

**Owner:** Kaleb

## 2026-12-11 - Publish website prices as "from" prices

**Decision:** Website prices are shown publicly on serlink.tech/studio as starting prices in TTD, before VAT. Starter from TTD 3,500, Business from TTD 7,500, Custom or Shop from TTD 15,000 (quoted), Care plan TTD 150 per month or TTD 1,500 per year. Items `SRLK-WEB-*` are in `references/erpnext-services.json`; not yet loaded into ERPNext (server returned HTTP 530).

**Why:** A first market check found the cheapest local vendor from TTD 2,500 (vendor marketing) and agency custom work from TTD 25,000 (unsourced). Named competitors publish no prices, so visible prices answer the top search question, filter weak leads and support the undercut-agencies position. Evidence is thin; revisit after real competitor quotes.

**Alternatives considered:** Hiding prices and quoting only on request.

**Owner:** Kaleb

## 2026-12-12 - 10-client goal extended to 31 January 2027

**Decision:** Keep the target of 10 clients and extend the deadline from 2026-12-12 to 2027-01-31. The December focus stays on closing RRINC LTD and SYLENG. Outreach to the other ERPNext leads restarts Mon 2027-01-04, as planned.

**Why:** The original 90-day window closed with 1 client (Domégen). Two warm deals are in play. The SYLENG quotation (SER-Q-SYLENG-2026-03) was sent on 2026-12-12. The hardware partner confirmed it can facilitate supply and approved the quote. RRINC is reviewing its ERPNext scope. December holidays leave little selling time, so January gives a realistic run at the remaining leads.

**Alternatives considered:** Resetting to a lower target, or starting a fresh 90-day window.

**Owner:** Kaleb

## 2026-12-12 - /level-up: draft-only ERPNext Quotation script

**Decision:** Build `scripts/erpnext_quotation.py`. It reads a quote JSON from `~/.serlink/proposals/content/<client>/` and creates a DRAFT Quotation in ERPNext. Kaleb reviews and submits in ERPNext.

**Method spec:**
- Constraint: every client on the way to 10 (deadline 2027-01-31) needs a quote, and quote entry in ERPNext is repeated work.
- EAD: Automate. About 80% deterministic (validate JSON, check items, create draft, verify totals, attach PDF), 0% AI, 20% manual (Kaleb reviews and submits). Eliminate is not an option, the quote has to exist in ERPNext Accounts and CRM.
- Process map:
  - Trigger: Kaleb runs the script for a client's quote file.
  - Data sources: quote JSON (new `erpnext_quote` block, ignored by the PDF generator), the PDF in `documents/<client>/`, ERPNext Lead, Customer, Item and Item Price.
  - Transformations: block lines become Quotation items in TTD, no taxes.
  - Decision points: refuse unknown items, non-Services or stock items (hardware stays off), missing Lead or Customer, or a duplicate title for the same party. Rate differing from the price list is flagged, the quote's rate wins.
  - Destination: DRAFT Quotation titled with the quote reference, PDF attached, draft name printed.
- Autonomy: L2 (drafted). Dry run by default, `--apply` held by the guard until Kaleb says yes. Never submits, cancels, amends or deletes.
- KPI: bucket is less cost. Metric is minutes from quote JSON to ERPNext draft, target under 2. Also count clients with a quote draft in ERPNext.
- Ship form: deterministic script (option 2), no AI step.

**Also changed:** Added three service Items to `references/erpnext-services.json` (SRLK-IT-INSTALL-MIGRATE 16,500, SRLK-IT-FIT-BURNIN 2,000, SRLK-IT-SUPPORT-MONTHLY 1,000). Added guard rules and tests for the new script. Added the `erpnext_quote` block to the SYLENG quote JSON (Option 2 services, support as 12 months).

**Result:** All seven catalog items loaded into ERPNext (three SYLENG, four SRLK-WEB). Role "SIAIOS Sales Drafts" set up by Kaleb. First run created draft SAL-QTN-2026-00002 for SYLENG (TTD 30,500, no taxes, PDF attached), verified. Bike Method Phase 1: run manually on each new client's quote and review the draft before trusting it.

**Alternatives considered:** Parsing the quote tables directly (fragile). Putting hardware on the Quotation (it is a pass-through, Serlink is not VAT registered).

**Owner:** Kaleb

> *Adapted from The Three Ms of AI™ © 2026 Nate Herk.*
