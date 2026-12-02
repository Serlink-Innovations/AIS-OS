# Business email setup (serlink.tech)

Decided 2026-11-29. See `decisions/log.md`.

## How it works

- **Receive:** Cloudflare Email Routing forwards @serlink.tech addresses to Kaleb's Gmail. Cloudflare has no mailbox.
- **Send:** Gmail "Send mail as" info@serlink.tech, through Brevo's free SMTP relay (about 300 emails a day).
- Zoho Mail is being replaced. `connections.md` still lists Zoho. Update it from the editor.

## Status as of 2026-11-29

- Done: forwarding works. Test mail arrives in Gmail, but lands in spam.
- Blocked: Brevo's sender verification code email to info@serlink.tech doesn't arrive.

## To do

1. Check Cloudflare > Email > Email Routing > Activity Log for the Brevo email: Forwarded, Rejected, or Dropped.
2. Verify the whole domain in Brevo instead of the single address: Brevo > Senders, Domains & Dedicated IPs > Domains > add serlink.tech. Add Brevo's records in Cloudflare DNS (DNS only, grey cloud):
   - TXT `brevo-code:...` (ownership)
   - CNAME `brevo1._domainkey` and `brevo2._domainkey` (DKIM)
   - TXT `_dmarc`: `v=DMARC1; p=none; rua=mailto:rua@dmarc.brevo.com`
3. Keep one SPF record only: `v=spf1 include:_spf.mx.cloudflare.net include:spf.brevo.com ~all`
4. Gmail filter: To `serlink.tech` > Never send it to Spam. Mark the spammed tests "Not spam".
5. Set up Gmail > Settings > Accounts > Send mail as > info@serlink.tech with Brevo's SMTP login.
6. Test sending to an outside address and confirm it reaches the inbox, with no "via" label.

## Gotchas

- Only addresses with a routing rule get forwarded, unless Catch-all is on.
- Gmail hides mail you send to yourself through a forward. Test from a different account.
- Only Cloudflare's MX records (route1/2/3.mx.cloudflare.net). No leftover Zoho MX records.
- Don't forward to an @serlink.tech address. That loops.
