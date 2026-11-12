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
