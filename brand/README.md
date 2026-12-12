# Serlink brand kit

Use this for anything client-facing: proposals, brochures, decks, emails, social posts, ERPNext print formats. Don't invent colors or contact details.

Scripts read `brand.json`. People read this page. Keep them in sync.

## Folders

| Folder | What goes here |
|---|---|
| `logo/` | Logo files. Name them by background: `serlink-logo-on-black.png`, `serlink-logo-on-white.png`, `serlink-mark.svg` |
| `fonts/` | Brand font files, if you pick any (`.ttf`/`.otf`) |
| `templates/` | Reusable layouts: letterhead, email signature, slide master, ERPNext print format |
| `images/` | Approved photos and graphics for marketing |

Public material only. This repo's remote is public, so client files go in `~/.serlink/proposals/`, never here.

## Logo

- `logo/serlink-logo-on-black.png` (448 x 131): wordmark "SERLINK / INNOVATIONS LTD / INFORMATION TECHNOLOGY SERVICES" with the blue atom circle.
- It sits on pure black. Any block behind it must be `#000000`, not navy or dark grey.
- Don't stretch, recolor, or add effects. Leave clear space around it about the height of the atom circle.
- `logo/serlink-logo-on-white.png` (3206 x 667, transparent): black lettering, blue circle, white atom lines. Used on white pages. The lettering was upscaled from the small file, so swap in the original design file if you find one.
- Missing: a vector (SVG). Add it here when you have it.

## Colors

| Role | Name | Hex |
|---|---|---|
| Brand | Black | `#000000` |
| Brand | Blue | `#224C8D` |
| Brand | Blue dark | `#154082` |
| Brand | White | `#FFFFFF` |
| Documents | Navy (headings) | `#0F2445` |
| Documents | Sky (accent line) | `#6DB5E7` |
| Documents | Ink (body text) | `#16202E` |
| Documents | Muted (notes) | `#6B7686` |
| Documents | Line / Tint | `#D5DBE3` / `#F3F5F8` |

Brand colors come from the logo. Document colors are what `scripts/proposal_pdf.py` uses; it reads them from `brand.json`, so change them there.

## PDFs

`scripts/proposal_pdf.py` brands every PDF from this folder. White pages, no banners.

- Page 1: logo top left, contact details top right, thin blue line below.
- Later pages: small logo, document title, thin grey line.
- Watermark: faint logo on every page. DRAFT is added when the content file sets `"draft": true` or its reference contains DRAFT.
- Tables: bold blue header text, blue line under it, thin grey row lines. No fills.
- Signatures: each content file sets its own wording with `signature.acceptance`. Default: "Signing below accepts the terms of this document."
- If the logo file is missing, it stops instead of building an unbranded PDF.

## Type

No brand font chosen yet. Documents use Helvetica (bold headings, regular body). If you pick one, drop the files in `fonts/` and update `brand.json`.

## Contact (public)

- Website: serlink.tech
- Demo sign-up: serlink.tech/demo
- Company email: info@serlink.tech
- Sales email: sales@serlink.tech (proposals, quotations, sales templates and anything sales related)
- WhatsApp: +1 (868) 730-9322

## Voice

Written tone lives in `references/voice.md`. Casual but professional, short sentences, no em dashes.
