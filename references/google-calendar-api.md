# Google Calendar API

Read-only access to the business Google account. Shared personal and Zoho calendars show up through that account. Script written 2026-11-08. Parked: Calendar runs on the claude.ai connector for now. Not yet tested against Google because OAuth setup hasn't been done.

## Setup (one time)
1. Open Google Cloud Console while signed in to the business account. Create a project, for example `serlink-aios`.
2. APIs & Services > Library. Enable **Google Calendar API**.
3. Google Auth Platform > Branding. Fill in the app name and emails. Audience: **External**.
4. Audience > **Publish app**. In Testing status, refresh tokens expire after 7 days. Skip this and the connection breaks weekly.
5. Clients > Create client > **Desktop app**.
6. Add to `.env`:
   - `GOOGLE_CLIENT_ID=...`
   - `GOOGLE_CLIENT_SECRET=...`
7. Run `python scripts/calendar_check.py auth` and approve with the business account. Google shows an "unverified app" warning because this is your own unverified app. Choose Advanced, then continue.

## Access
- Scope: `https://www.googleapis.com/auth/calendar.readonly`. No create, edit, or delete.
- Auth header: `Authorization: Bearer <access token>`. The script gets a short-lived access token from `GOOGLE_REFRESH_TOKEN` on each run.
- Run: `python scripts/calendar_check.py` for 7 days, or `python scripts/calendar_check.py 30` for 30.

## Common queries
- Calendars: `GET https://www.googleapis.com/calendar/v3/users/me/calendarList`
- Events: `GET https://www.googleapis.com/calendar/v3/calendars/<url-encoded id>/events?timeMin=<RFC3339>&timeMax=<RFC3339>&singleEvents=true&orderBy=startTime`

## Gotchas
- `orderBy=startTime` requires `singleEvents=true`.
- Calendar IDs contain `@` and `#`, so URL-encode them.
- `invalid_grant` means the refresh token was revoked or expired. Re-run `auth`.
