# Notion API

Internal integration `serlink-aios`. Verified 2026-11-08.

## Access
- Token: `NOTION_API_KEY` in `.env`
- Headers: `Authorization: Bearer <token>`, `Notion-Version: 2022-06-28`, `Content-Type: application/json`
- The integration only sees pages shared with it. After cleanup on 2026-11-08 that was 15 items.
- It can read and create content. Treat edits to existing pages as needing Kaleb's say-so.

## Where things go
- Sales scripts and outreach: Sales Wiki database, `18db33a9-6fcc-809b-a8fa-c64c18b24990`. Title property is `Page`. Use the `Tags` property (for example `Resources`).
- Outreach Scripts page: `412b33a9-6fcc-8113-baf3-d0bafd898b8a`
- Reusable message templates go in Sales Wiki with title `Template: <name>` and tag `Resources`. Client-specific versions use `<CLIENT>: <name>` and tag `Client Materials`.
  - Template: Demo Follow-up: `41cb33a9-6fcc-8104-a6c2-c0b31626deaf` (use during the demo trial, before the proposal)
  - Template: Proposal Follow-up: `41cb33a9-6fcc-8148-a655-c121b0b8bf50` (use after the proposal goes out)
  - ERPNext Explainer: Client Messages: `41cb33a9-6fcc-8154-aff1-d8a49e8a1a65` (short and full versions)
- Projects database: `18db33a9-6fcc-80bc-815a-fd6aa9d3fa42`
- Meeting Notes database: `18db33a9-6fcc-80bb-877f-da2b83c091ff`
- Client Deployments database: `416b33a9-6fcc-81f4-ad98-e2a82a1f0c6a` (under Business Operations Inventory). One row per client, non-secret ERPNext toolkit inputs.
- Deployment Users database: `416b33a9-6fcc-818d-b095-fc4fc1b47539`. Users per client, linked by the `Client` relation.
- Export to toolkit files with `python scripts/deploy_config.py export <slug> [--push]`. Output goes to `~/.serlink/clients/`, never this repo. Never store secrets in Notion.

## Common queries
- Who am I: `GET https://api.notion.com/v1/users/me`
- Search: `POST /v1/search` with `{"page_size": 50}`
- Query a database: `POST /v1/databases/<id>/query`
- Read page content: `GET /v1/blocks/<page id>/children?page_size=100`
- Create a page: `POST /v1/pages` with `parent`, `properties`, and `children`

## Gotchas
- Internal integrations can't create top-level workspace pages. Use a database or page as the parent.
- Notion's template content was cleared on 2026-11-08. Sales Wiki now holds Outreach Scripts, Playbook, Pitches, and OKRs.
- To remove a page or database through the API, PATCH it with `{"archived": true}`. It goes to Notion Trash.
