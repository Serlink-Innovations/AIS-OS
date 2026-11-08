# Connections

Registry of every system your AIOS can reach. Filled by `/onboard` from Q4-Q7 answers; expanded over time as you wire new tools. `/audit` checks this file for domain coverage and freshness.

| # | Domain | Tool | Mechanism | Auth | Last checked |
|---|---|---|---|---|---|
| 1 | Revenue / Financials | Business bank account (not connected); ERPNext Accounts (connected read-only) | key+ref (ERPNext only) | Read-only API user, `.env` | 2026-11-08 |
| 2 | Customer interactions | WhatsApp | not yet connected | — | — |
| 3 | Calendar | Google Calendar (business account only for now; personal Google and Zoho Calendar not feeding in yet) | mcp (claude.ai Google Calendar connector, interim) | claude.ai login, `serlinkinnovationsltd@gmail.com` | 2026-11-08 |
| 4 | Communication | Slack; email; social media; Microsoft Teams | not yet connected | — | — |
| 5 | Project / task tracking | ERPNext Project Management | key+ref | Read-only API user, `.env` | 2026-11-08 |
| 6 | Meeting intelligence | OneDrive for meeting recordings and records | not yet connected | — | — |
| 7 | Knowledge / files | ERPNext Files and Wiki (connected read-only); Notion (connected, read and create); OneDrive (not connected) | key+ref (ERPNext, Notion) | Read-only API user and Notion integration token, `.env` | 2026-11-08 |
| 8 | Sales pipeline / CRM | ERPNext CRM (Lead, Opportunity, Customer, Quotation) | key+ref | Read-only API user, `.env` | 2026-11-08 |

**Direction:** APIs are the long-term target. Google Calendar stays on MCP for now. The parked API script is `scripts/calendar_check.py`.

**Mechanism options:** `mcp` (MCP server), `script` (Python/Bash hitting an API, in `scripts/`), `export` (CSV/JSON dump pipeline), `key+ref` (`.env` key + `references/{tool}-api.md` guide), `not yet connected`.

When you wire a new tool, also save `references/{tool}-api.md` capturing endpoints, auth flow, and common queries — researched-once-saved-forever.
