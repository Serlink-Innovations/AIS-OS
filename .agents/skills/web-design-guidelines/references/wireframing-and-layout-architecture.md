
# Wireframing & Layout Architecture

Turn a page's purpose and content into a responsive skeleton: what goes on the page, in what order, how it's grouped, and how it reflows from a phone to a wide desktop. This sits between planning (sitemap, user flows) and styling (colors, type, components). A good wireframe settles structure so later visual work doesn't have to fight it.

This skill is project-agnostic. Don't assume a particular brand, industry or codebase — take those from the user's request, their files or the conversation, and fall back to sensible neutral defaults when nothing is given.

## 1. Establish context first

Before drawing anything, pin down the following from what's available. Ask only about gaps that would actually change the layout; otherwise pick a reasonable default and say so.

- **Page type and goal** — landing page, product listing, product detail, checkout, dashboard, settings, article, docs, portfolio, etc. What single action or outcome should the page drive?
- **Audience and device mix** — mostly phone traffic (consumer, local business, social-driven) vs. mostly desktop (B2B tools, admin, data-heavy apps). This decides where you spend effort, not whether you do mobile.
- **Content inventory** — what actually needs to be on the page. If unknown, use realistic placeholder blocks labelled by purpose ("3 testimonials", "pricing table, 3 tiers"), not lorem ipsum walls.
- **Stack and existing system** — plain HTML/CSS, Tailwind, Bootstrap, a component library, a framework. If the project already has breakpoints, a spacing scale or design tokens, reuse them rather than inventing new ones.
- **Fidelity wanted** — a quick low-fi sketch to discuss, or a coded skeleton ready to style.

If a sitemap/IA or design-token system already exists (from the user or another skill), build on it.

## 2. Core layout principles

These defaults work for most products. Treat them as starting points and adjust to the project's own system when one exists.

**Mobile-first flow.** Design the narrowest layout first (single column, ~320–480px), then add columns and side-by-side arrangements as space allows. Mobile forces you to decide priority order, and that order should usually survive on larger screens. Common breakpoints: `640px` (large phone), `768px` (tablet), `1024px` (laptop), `1280px+` (desktop). Prefer content-driven breakpoints — add one where the layout actually starts to break, not because a device exists.

**Visual hierarchy and reading order.** Put the most important content and primary action where eyes land first. Text-heavy pages read in an F-pattern; sparse, visual pages in a Z-pattern. One clear primary call-to-action per view; secondary actions look secondary. DOM order should match visual order on mobile so screen-reader and keyboard users get the same sequence.

**Grid and alignment.** A 12-column grid is a flexible desktop default (divides into 2, 3, 4, 6); 4 columns on mobile, 8 on tablet. Data-dense apps often do better with a fixed sidebar + fluid content area. Constrain reading width (~60–75 characters, roughly `max-width: 65ch`) and set a container max-width (commonly 1140–1440px) so wide screens don't stretch content. Use CSS Grid for two-dimensional page structure and Flexbox for one-dimensional rows and stacks.

**Proximity and spacing.** Things that belong together sit close; unrelated groups get clear separation. Use one consistent spacing scale (a 4px or 8px base is typical). Rough guide: label↔input or heading↔its text `4–8px`; items within a group `12–24px`; between components `24–48px`; between page sections `48–96px` on desktop, roughly half that on mobile.

**Touch and pointer ergonomics (Fitts's Law).** Interactive targets at least `44×44px` (WCAG 2.5.5 / Apple HIG; Material uses 48dp), with ~8px or more between adjacent targets. On mobile, keep frequent actions within thumb reach (lower and middle of the screen); sticky bottom bars suit primary mobile actions in apps and checkouts.

**Whitespace is structure.** Spacing signals grouping and importance more cheaply than borders and boxes. If a layout feels cluttered, remove containers and increase spacing before adding dividers.

**Resilience.** Plan for real content: long names, translated text (often 30%+ longer), missing images, empty, loading and error states, one item vs. hundreds. Avoid fixed heights on text containers. Nothing should cause horizontal scroll at 320px.

## 3. Common page patterns

Starting skeletons — adapt them to the actual content inventory:

- **Landing / marketing page:** header + nav → hero (pick a variant from section 3a) → social proof → benefits/features → how it works → testimonials or case studies → pricing or offer → FAQ → final CTA → footer. Section order is a starting point too: reorder or drop sections to fit the content and goal.
- **Product listing / catalogue:** header → filters (sidebar on desktop, drawer or sheet on mobile) → sort bar + result count → card grid (1 col mobile, 2 tablet, 3–4 desktop) → pagination or load more.
- **Product / service detail:** media gallery beside key info and primary action on desktop, stacked on mobile with the action near the top → details/specs → reviews → related items. Consider a sticky add-to-cart / book bar on mobile.
- **Dashboard / app screen:** persistent nav (sidebar on desktop, bottom tabs or menu on mobile) → page header with title and primary action → KPI summary row → main content (tables, charts) → secondary panels. Tables need a mobile strategy: card view, horizontal scroll inside a container, or priority columns.
- **Article / docs:** narrow readable column, optional table of contents (sidebar on desktop, collapsible on mobile), clear heading rhythm, related content at the end.
- **Forms / checkout:** single column, one task per step, progress indicator for multi-step, order summary beside the form on desktop and collapsible above it on mobile.

## 3a. Section variants: choose, don't default

Every major section has several valid layouts. Don't reuse the same one on every project. In particular, don't default to the split hero (text left, image right). Pick the variant that fits the **content you actually have** (strong photo? product UI? video? only words?), the **goal** (sign up, explore, book, buy), and the **design direction** (from the design-inspiration-research skill if it ran). When a project would benefit, offer 2–3 hero variants as low-fi options and say which you recommend and why.

**Hero variants**
- **Split** — text on one side, visual on the other. Safe for most SaaS and services. Stacks text first on mobile.
- **Centered statement** — big headline, short subline and CTA, centred, with lots of space or a quiet background. Best for a strong message and confident brands.
- **Full-bleed image / video** — photo or muted looping video behind the text, with an overlay for contrast. Good for travel, hospitality, food, events and real estate. Needs a fallback image and a reduced-motion option.
- **Product showcase** — headline above a large screenshot or device mockup that overlaps the next section. Good for apps and SaaS.
- **Typographic / editorial** — oversized type is the visual, with no image. Good for agencies, studios, portfolios and personal brands.
- **Search / action-first** — the hero is a tool: search bar, booking widget, quote form or calculator. Good for marketplaces, directories, booking and lead generation.
- **Bento / collage** — a grid of tiles mixing the value proposition, stats, product snippets and proof. Good for feature-rich products. Can look busy; collapse to a single column on mobile.
- **Carousel / slider** — use rarely. Few people get past the first slide; only for genuinely equal offers, with controls and no fast auto-rotate.
- **Asymmetric / layered** — off-grid image, overlapping cards, angled or curved section edge. Use for a distinctive look; keep the DOM order logical.
- **Minimal / no hero** — content starts straight away (e.g. product grid, article, dashboard). Use when the user came to do something, not to be persuaded.

Hero sizing: don't force `100vh`. Let the next section peek above the fold on desktop so people know to scroll, and keep the headline and CTA visible on a 360px-wide phone without scrolling.

**Other section variants**
- **Social proof:** logo strip, single big testimonial, testimonial grid or wall, stats row, case-study cards, ratings badge, short video quote.
- **Features / benefits:** icon grid (3 or 4 columns), alternating image/text rows (zig-zag), tabs, sticky-scroll (text scrolls while the visual stays fixed and changes), bento grid, comparison table, numbered steps.
- **How it works:** numbered steps in a row, vertical timeline, short video or animated diagram.
- **Pricing:** 2–4 tier cards with one highlighted, monthly/yearly toggle, single plan with a feature list, "contact us" for custom, comparison table below the cards.
- **FAQ:** accordion, two-column list, search plus categories for long FAQs.
- **Final CTA:** full-width band, split with a form, card floating over the footer, sticky bottom bar on mobile.
- **Footer:** minimal one-line, multi-column sitemap, "fat" footer with newsletter and contact, big brand wordmark.

Vary rhythm down the page: alternate dense and airy sections and full-bleed and contained widths so the page doesn't read as a stack of identical boxes.

## 4. Output formats

Match fidelity to what the user asked for.

**Low-fi wireframe (for discussion):** an annotated block layout per breakpoint — ASCII boxes, a simple diagram, or labelled lists — showing order, grouping, column spans and behaviour notes. Show mobile and desktop at minimum; add tablet when it differs meaningfully.

```
MOBILE (360)              DESKTOP (1280, 12-col)
[Header: logo | menu]     [Header: logo | nav x5 | CTA          ]
[Hero: H1, sub, CTA]      [Hero text (cols 1-6) | Visual (7-12)]
[Visual]                  [Logos strip - full width            ]
[Logos (scroll)]          [Feature x3 - 4 cols each            ]
[Feature] x3 stacked      ...
```

**Coded skeleton (token-efficient handoff):** semantic HTML5 landmarks (`<header>`, `<nav>`, `<main>`, `<section>` with headings, `<aside>`, `<footer>`) plus layout-only CSS or utility classes in the project's stack. Keep it structural: grid/flex rules, spacing, breakpoints and placeholder content blocks — no final colors, fonts or decoration. Reference the project's spacing and breakpoint tokens or CSS custom properties if they exist; otherwise define a small neutral set (e.g. `--space-*`, `--container-max`) so styling can slot in later.

**Layout spec (written):** when the user wants decisions rather than code — per section: purpose, content, column span per breakpoint, spacing, and behaviour (sticky, collapsible, carousel vs. grid).

## 5. Before handing off, check

- Content order makes sense read top-to-bottom on a phone, and matches DOM order.
- One obvious primary action per view.
- Hero and section variants were chosen for this project's content and goal, not defaulted (no automatic split hero), and the choice is stated.
- No horizontal scroll at 320px; text columns stay readable at very wide widths.
- Tap targets meet 44×44px with space between them.
- Spacing follows one consistent scale; related items are visibly grouped.
- Edge cases considered: long text, empty/loading/error states, many vs. few items.
- Nothing project-specific was assumed that the user didn't provide.

End with a short list of open decisions (e.g. "testimonials as carousel or grid?") so the next step — visual design, components or copy — starts from a clear base.
