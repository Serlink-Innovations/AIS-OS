
# Stock Media Sourcing

Gather image and video content for websites and apps from free stock libraries, check that each asset can actually be used, and hand it over ready to drop into the build: named, sized, optimized and credited.

This skill sits alongside the other web/app design skills:
- **discovery-and-information-architecture** → tells you which pages and sections need media.
- **wireframing-and-layout-architecture** → tells you each slot's aspect ratio and size (hero, card, avatar, background video).
- **visual-system-and-design-tokens** → tells you the palette and mood the media must match.
- **copywriting-and-microcopy** → supplies alt text tone and the headline that sits over the image.
- **component-and-form-engineering** → consumes the final files (`<picture>`, `srcset`, `<video>` components).
- **design-inspiration-research** → is for *references to learn from*; this skill is for *assets you will ship*. Never ship a Dribbble/Behance shot as content.

If any of that context already exists in the conversation or project, use it. If not, ask at most one short question (usually: brand mood + which pages), then proceed with sensible defaults.

---

## 1. Build the media brief first

Before searching, write a short shot list. One row per slot:

| Slot | Page/section | Type | Aspect | Min size | Subject / mood | Notes |
|---|---|---|---|---|---|---|
| hero-home | Home hero | video (loop) | 16:9 | 1920×1080 | team collaborating, warm light | text overlays left third — needs quiet negative space |
| card-web-dev | Services card | photo | 4:3 | 1200×900 | laptop code close-up | brand blue tones |

Rules for the brief:
- **Aspect + size come from the layout**, not from what the search returns.
- **Note text overlay zones** — the image needs calm negative space where copy will sit.
- **Note the audience/locale.** For a regional business (e.g. Caribbean clients), search for people, places and settings that look like that market rather than generic Silicon Valley offices. Add location terms ("Caribbean", "Trinidad", "tropical city", "West Indian") and diverse-people terms.
- **One visual through-line**: pick 2–3 shared traits (lighting, colour temperature, lens style, people vs. no people) so the set looks like one brand, not a collage.

---

## 2. Where to search (pick by need)

Always confirm a site's current license page before relying on it — terms change.

### Photos
| Source | Strength | License notes |
|---|---|---|
| **Unsplash** (unsplash.com) | Highest-quality editorial/lifestyle photos | Unsplash License: free commercial use, no attribution required (appreciated). Can't sell unaltered copies or build a competing stock service. Unsplash+ images are paid — skip unless the user has a plan. |
| **Pexels** (pexels.com) | Photos *and* videos, good people/business shots | Pexels License: free commercial use, attribution not required. No selling unaltered copies; don't imply endorsement by identifiable people. |
| **Pixabay** (pixabay.com) | Photos, vectors, illustrations, video, music | Pixabay Content License: free commercial use. No standalone resale; check for trademarks/logos/people in sensitive uses. |
| **Openverse** (openverse.org) | Search engine across Creative Commons sources | Each item has its own CC license — read it. Prefer CC0 / CC BY; avoid NC (non-commercial) and ND (no-derivatives) for client work. |
| **Kaboompics, StockSnap, Burst (Shopify), Reshot** | Niche: product flat-lays, e-commerce, lifestyle | Check each item's page. |
| **Wikimedia Commons** | Real places, landmarks, history | Per-file license; often CC BY-SA (share-alike) — attribution required. |

### Video
| Source | Strength | Notes |
|---|---|---|
| **Pexels Videos** | Best all-round free video, up to 4K | Same Pexels License |
| **Pixabay Videos** | Broad, includes motion backgrounds | Same Pixabay License |
| **Coverr** (coverr.co) | Short loops made for website hero backgrounds | Check current free vs. paid tier |
| **Mixkit** (mixkit.co) | Polished clips, also music/SFX | Mixkit's own license — read the per-category terms |
| **Videvo** | Large mix of free + premium | Free items vary: some need attribution — check the label on each clip |

### Illustrations & icons (when photography isn't right)
- **unDraw** — customizable flat illustrations, recolour to brand primary.
- **Storyset, DrawKit, Open Peeps, Humaaans** — check per-site free-tier attribution rules (Storyset free tier requires attribution).
- **Icons**: Lucide, Heroicons, Phosphor, Tabler (open-source licenses like MIT/ISC) — pick ONE family per product.

### Avoid
- Google Images, Pinterest, Instagram, Dribbble, Behance as content sources — no usable license.
- AI-image sites whose terms are unclear for commercial use.
- Anything with visible logos, trademarks, recognizable artworks or branded products unless the use is clearly editorial.

---

## 3. How to search

**With tools available:**
1. Use web search / page fetch to run queries on the source sites (e.g. `site:unsplash.com/photos caribbean office team`, or open `https://www.pexels.com/search/<query>/` / `https://unsplash.com/s/photos/<query>`).
2. If a browser tool is available and the user wants it, browse the search result pages directly and open candidate asset pages to read the photographer name, license and available sizes.
3. If the user has API keys (Unsplash Access Key, Pexels API key, Pixabay key), you can call the APIs from code — see §6.
4. Run **3–5 query variations per slot**: literal subject, mood/concept, setting/locale, and an orientation filter (`orientation=landscape|portrait|squarish`). Synonyms matter: "developer" vs "programmer" vs "coding" return very different sets.

**Without network access to the sites** (shell downloads are often blocked): still produce the curated list with direct asset-page links and search URLs, and tell the user plainly which files they'll need to download themselves (or attach) so you can optimize them.

---

## 4. Vet every candidate

Keep 2–3 candidates per slot, then choose. Check:

- **License**: free commercial use? attribution required? any NC/ND/SA? premium/plus marker?
- **Resolution**: at least the slot's min size (ideally 2× for retina heroes).
- **Composition**: subject placement fits the crop at every breakpoint; negative space where text overlays; no awkward crops of faces/hands on mobile.
- **Brand fit**: colour temperature and mood match the token palette; consistent with the rest of the set.
- **People**: identifiable people should not be shown in a sensitive/negative context, or implied to endorse the business. Prefer representative, diverse casting that matches the audience.
- **Overuse**: very famous stock shots look generic — prefer less-downloaded alternatives for hero slots.
- **Video specifics**: loopable (or trimmable to a clean loop), no camera shake, no burned-in watermark, 8–20 s for backgrounds, works muted.

---

## 5. Deliverables

### A. Media manifest (always)
A table — or `media-manifest.json` / `.csv` when the user is building in code — with one row per chosen asset:

```json
{
  "slot": "hero-home",
  "type": "video",
  "source": "Pexels",
  "page_url": "https://www.pexels.com/video/...",
  "creator": "Name",
  "creator_url": "https://www.pexels.com/@...",
  "license": "Pexels License",
  "attribution_required": false,
  "file": "assets/video/hero-home.mp4",
  "poster": "assets/img/hero-home-poster.webp",
  "dimensions": "1920x1080",
  "alt": "",
  "alternates": ["https://www.pexels.com/video/..."]
}
```

### B. Credits block
Even when not required, offer a credits page/section or HTML comment — good practice and protects the client:
`Photo by <a href="creator_url">Name</a> on <a href="source_url">Unsplash</a>`

### C. Optimized files (when files are in hand)
- **File names**: `slot-subject-width.ext`, lowercase, hyphens (`card-web-dev-1200.webp`).
- **Images**: export WebP (and AVIF if the stack supports it) with a JPEG fallback; responsive widths e.g. 480 / 768 / 1200 / 1920. Target hero < 250 KB, cards < 120 KB. Strip EXIF/GPS metadata.
  ```bash
  # ImageMagick / cwebp examples
  magick in.jpg -resize 1200x -strip -quality 82 out-1200.jpg
  cwebp -q 80 out-1200.jpg -o out-1200.webp
  ```
- **Videos**: H.264 MP4 (plus WebM/VP9 optional), no audio track for backgrounds, 720p–1080p, ideally < 3–5 MB for a hero loop, plus a poster frame image.
  ```bash
  ffmpeg -i in.mp4 -t 12 -an -vf "scale=1920:-2" -c:v libx264 -preset veryfast -crf 26 -movflags +faststart hero.mp4
  ffmpeg -i hero.mp4 -ss 1 -frames:v 1 hero-poster.jpg
  ```
- **Mobile**: provide a portrait/mobile crop or a static image fallback for background video; respect `prefers-reduced-motion`.

### D. Alt text
Write alt text per image (describe purpose, not "image of"); decorative images get `alt=""`. Hand tone questions to **copywriting-and-microcopy**.

### E. Handoff snippet (optional)
For coded builds, a ready `<picture>` / `<video>` snippet per slot for **component-and-form-engineering** to drop in:
```html
<picture>
  <source type="image/avif" srcset="card-web-dev-768.avif 768w, card-web-dev-1200.avif 1200w">
  <source type="image/webp" srcset="card-web-dev-768.webp 768w, card-web-dev-1200.webp 1200w">
  <img src="card-web-dev-1200.jpg" alt="Developer reviewing code on a laptop" width="1200" height="900" loading="lazy" decoding="async">
</picture>
<video autoplay muted loop playsinline poster="hero-home-poster.webp">
  <source src="hero-home.mp4" type="video/mp4">
</video>
```

---

## 6. API usage (when the user provides keys)

Never hard-code keys in front-end code or commit them; read from environment variables. Check each API's current docs for rate limits.

- **Unsplash API** (`https://api.unsplash.com/search/photos?query=...&orientation=landscape`, header `Authorization: Client-ID $UNSPLASH_ACCESS_KEY`). API guidelines require: hotlinking the returned image URLs, calling the photo's `links.download_location` endpoint when a photo is actually used/downloaded, and crediting the photographer and Unsplash with links.
- **Pexels API** (`https://api.pexels.com/v1/search?query=...` and `/videos/search`, header `Authorization: $PEXELS_API_KEY`). Terms ask for a visible link back to Pexels and credit to the creator where possible.
- **Pixabay API** (`https://pixabay.com/api/?key=$PIXABAY_KEY&q=...` and `/api/videos/`). Terms ask you to show where results come from and to download images to your own server rather than permanently hotlinking.

For a site that will pull images dynamically (e.g. a CMS image picker), build the integration server-side and keep attribution rendered next to each image.

---

## 7. Workflow summary

1. Read existing context (sitemap, wireframes, tokens, copy) — or ask one question.
2. Write the shot list with aspect, size, mood, overlay zones, locale.
3. Search 3–5 queries per slot across the right sources.
4. Vet → shortlist 2–3 per slot → pick one, keep alternates.
5. Deliver: manifest + credits + (if files available) optimized files + alt text + snippets.
6. Flag anything the user must do: download blocked files, buy a premium asset, get a model release, or confirm a license with the client.

## Guardrails
- Never strip or fake attribution, never remove watermarks, never present paid/premium assets as free.
- Don't download or use photos of real public figures or anyone identifiable in a way that implies endorsement.
- Don't use stock people as fake staff, fake testimonials or fake customer reviews — label stock clearly or use real team photos.
- Licenses are summarized here for convenience and can change; link the license page in the manifest and tell the user to confirm for high-stakes or paid client work.
