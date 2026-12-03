# Data Protection: Trinidad and Tobago

Researched 2026-11-11. Not legal advice. Re-check the status before relying on it, and have a lawyer review client-facing terms once Serlink signs bigger clients.

## Status of the Data Protection Act, 2011 (Chap. 22:04)

- In force since 6 January 2012: Part I (including section 6, the General Privacy Principles) and sections 7 to 18, 22, 23, 25(1), 26 and 28. These cover the Office of the Information Commissioner.
- In force since 20 August 2021: sections 42(a) and (b), on sensitive personal information.
- Not in force: the detailed rules for private organisations (Part IV), penalties and enforcement (Part V), breach notification, and the detailed cross-border transfer rules. No timetable has been set. A reform bill has been discussed since 2018, but none was found.
- Sources disagree slightly. The official consolidated text and DLA Piper say section 6 is in force. One governance summary says the principles are unproclaimed. Treat section 6 as in force.
- Section 6 applies to "all persons who handle, store or process personal information belonging to another person". That includes Serlink when client data sits on our servers.

## The section 6 principles, and what Serlink does

| Principle | What we do |
|---|---|
| Responsible for information under its control | The client controls its customer data. Serlink only stores it for the agreed purpose. |
| Purpose identified at collection | Demo data is for the trial only. Live data is for running the client's ERPNext. |
| Knowledge and consent of the individual | Individual customers in a demo must have agreed, or made-up names are used. Business customers are not personal information. |
| Collect only what is necessary | Demos use names and contact details only. |
| Keep only as long as necessary; no other use without consent | Demos are deleted automatically at expiry, or sooner on request. Demo data is never moved into a live system. |
| Accurate and current | The client's responsibility. ERPNext lets them correct records. |
| Safeguards suited to sensitivity | Separate site per client, unused logins disabled, lockout after 5 failed logins, HTTPS, root-only credentials file. |
| Sensitive information protected | Never in demos: ID numbers, bank or card details, health, or other sensitive categories. |
| Policies available to individuals | Privacy notice at serlink.tech/privacy (live since 7 Nov 2026). The 11 Nov update adds real data in demos and data in hosted client systems. Source: `serlink-web/src/app/privacy/page.tsx`. |
| Access and the right to challenge | In the privacy notice: email with "Privacy request" in the subject, free, answered within 30 days. Requests from a client's customers go to that client, and we help. |
| Transfers outside T&T need comparable safeguards | Demos are hosted in T&T. Cloud hosting (Vultr Miami) stores data in the US, so proposals must say so and the client chooses. Local hosting keeps data in T&T. |

## Rules for demos with real data

1. Use the disclaimer in the proposal ("Using your own data in the demo") and the ERPNext email template "ERPNext Proposal and Demo Access".
2. Disable job-role logins the client will not use, and turn on login lockout (5 attempts, 600 seconds).
3. Get the client's written yes. A WhatsApp reply is enough.
4. Delete the demo at expiry. Never promote a demo to a live system.

## Live client systems

- Every proposal includes the "How we handle your data" section. Copy it from `~/.serlink/proposals/content/rrinc/rrinc-erpnext-proposal.json`. It covers purpose, location, access, security, backups, the client's customers, and deletion within 30 days after the service ends.
- Backup standard, from the toolkit's `docs/installation/backup-and-recovery.md`: nightly `backup_site.sh` from cron, GPG-encrypted (`SBS_BACKUP_GPG_RECIPIENT`), 30 days kept locally, a copy off the server, and a monthly test restore logged.
- Track each client in Notion Client Deployments: Nightly backup scheduled, Backups encrypted (GPG), Off-server backup location, Last restore test, Data location, Data consent confirmed.

## Open items

- Choose the off-server backup destination. The toolkit does not copy backups off the server. It must be in place before the first live client (RRINC) goes live, because the proposal commits to it.
- Publish the 11 Nov privacy notice update (serlink-web, not yet pushed).

## Sources

- Data Protection Act, Chap. 22:04, consolidated text: https://rgd.legalaffairs.gov.tt/laws2/Alphabetical_List/lawspdfs/22.04.pdf
- DLA Piper, Data Protection Laws of the World, Trinidad and Tobago: https://www.dlapiperdataprotection.com/?c=TT
- Governance Atlas, Trinidad and Tobago (researched Aug 2026): https://atlas.ayoadeabel.tech/countries/trinidad-tobago
- Lex Mundi data privacy guide, Trinidad and Tobago: https://www.lexmundi.com/guides/data-privacy-guide/jurisdictions/caribbean/trinidad-and-tobago/
