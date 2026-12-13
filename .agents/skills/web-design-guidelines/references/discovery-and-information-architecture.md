
# Discovery & Information Architecture

## Purpose
Decide *what* exists on a site and *how people find it* before anyone writes copy, picks colors or builds components. The output is a structure plan another skill (or person) can build from. It works for any kind of project and any audience; nothing here assumes a particular business, industry, country or tech stack.

## 1. Discovery: understand the project first
Gather these before proposing structure. Pull answers from what the user already said, their existing site, or attached material; ask only for what is genuinely missing and decides the structure (usually 1–3 questions). When the user wants speed, state reasonable assumptions and proceed.

- **Project type** — sets the structural pattern (see section 3).
- **Owner and purpose** — who runs it and what it must achieve (leads, sales, sign-ups, donations, bookings, support deflection, reading, internal task completion).
- **Audiences** — the 1–3 main user groups, and the top task each arrives to do. Different audiences may need different entry paths.
- **Primary and secondary actions** — the one action that matters most, plus supporting ones. Some sites (docs, intranets, content) optimize for *findability*, not conversion; say so.
- **Content inventory and scale** — what content exists or is planned, and how much (5 pages vs 5,000 products vs a growing blog changes everything).
- **Constraints** — languages/regions, legal or compliance pages, accessibility needs, CMS or platform limits, logged-in vs public areas.
- **For redesigns** — what the current structure is, what's broken (analytics, complaints, search logs if available), and which URLs must be preserved or redirected.

## 2. Core principles
These explain *why* structures work; apply them with judgment rather than as hard limits.

- **Follow conventions (Jakob's Law).** Users spend most of their time on other sites, so put things where they expect: logo top-left linking home, primary nav at the top (or a sidebar for apps and docs), utility links (contact, legal, account) in header utility area or footer.
- **Keep choices scannable (Hick's Law).** Roughly 5–7 top-level nav items is a good default because each extra item slows the decision. Large sites can exceed it with grouping (mega menus, categories, faceted filters) rather than a long flat list.
- **Shallow beats deep, but clarity beats both.** Aim for key content within about 3 clicks, but a clear path of 4 obvious steps beats 2 confusing ones. Don't flatten by cramming.
- **Label in the user's words.** Use terms the audience would search for ("Pricing", "Shoes", "Get help"), not internal jargon, brand-cute names or icon-only labels. Recognition beats recall.
- **Respect scanning patterns (F/Z).** People scan top and left first, so the most important navigation, page purpose and primary action belong along those sightlines in the outline order.
- **Every page answers three questions fast:** where am I, what can I do here, where can I go next. For entry pages, also state what's offered and for whom near the top.
- **Plan more than one way in.** Navigation, search, internal links, breadcrumbs (for hierarchies deeper than 2 levels), and landing pages for traffic that arrives from search or ads, not the homepage.
- **Design for growth.** Choose categories that will still make sense when content doubles; avoid one-off "Misc" or "Other" buckets.
- **Accessibility is structural.** Logical heading order, consistent nav placement, descriptive link text and skip-to-content all start at the IA stage.

## 3. Pick the structural pattern for the project type
Use the matching pattern as a starting point, then adapt. Mixed projects (e.g. a SaaS with docs and a blog) combine patterns under one top nav.

- **Marketing / service / local business** — Home, Services or Products (with detail pages if more than ~3), About, Proof (work, case studies, reviews), Pricing (if public), Contact/Book. Hub-and-spoke from the homepage.
- **E-commerce** — Category hierarchy → filtered listing → product detail → cart → checkout → confirmation. Search, filters and account are first-class. Policy pages (shipping, returns) in the footer and linked from product/cart.
- **SaaS / web app** — Split the *public site* (marketing pattern + pricing, docs, sign-in) from the *app* (dashboard, core objects, settings, account/billing). App nav is usually a persistent sidebar organized by objects or tasks.
- **Documentation / knowledge base** — Organized by user task or journey (Get started → Guides → Reference → Troubleshooting), with prominent search, sidebar tree, breadcrumbs and "next step" links.
- **Content / blog / media** — Topic categories or sections, archive and tag pages, author pages, search, and related-content links; the article page is the most important template.
- **Portfolio / personal** — Work (with project detail pages), About, Contact; often a single page plus project pages is enough.
- **Nonprofit / community / education** — Separate audience paths (donors, volunteers, people seeking help, members), each with its own clear action.
- **Intranet / internal tool** — Organize by tasks employees do, not by org chart.

## 4. Workflow
1. **Discover** — capture the facts in section 1 (or your stated assumptions).
2. **Map the sitemap** — build a hierarchical tree using the matching pattern; mark which items are in the primary nav, utility nav, and footer. Note templates that repeat (e.g. "Product detail ×N").
3. **Map key user flows** — for each main audience, write the path from entry point to their primary action (e.g. Search result → Service page → Book form → Confirmation). Flag dead ends and extra steps.
4. **Outline each key page** — list its sections in order. Pick the order from the page's job rather than one fixed formula. Common orders:
   - *Persuasion page (home, landing, service):* what it is and who it's for + primary action → proof → benefits/features → objections/FAQ → final action.
   - *Product or item detail:* name, key info and primary action → details/specs → reviews or proof → related items.
   - *Listing/category:* title and context → filters/sort → items → pagination.
   - *Article/doc:* title, summary → body with headings → next steps/related.
   - *App screen:* page title and primary action → main working area → secondary panels.
   - *Contact/form page:* purpose → form (minimal fields) → alternatives (phone, address, hours) → what happens next.
5. **Check** — every page reachable, every audience has a path to its action, labels make sense to an outsider, nothing important deeper than necessary, required pages present (privacy, terms, accessibility, cookies, 404 where relevant). For redesigns, list redirects for moved or removed URLs.

## 5. Output format (compact handoff)
Return Markdown only, in this order, keeping it skimmable:

1. **Project summary** — 3–6 bullets: type, purpose, audiences, primary action(s), key constraints, any assumptions made.
2. **Sitemap** — an indented Markdown tree. Tag nav placement, e.g. `[primary]`, `[utility]`, `[footer]`, and repeated templates as `×N`.
3. **Key user flows** — one line per audience: `Audience: step → step → goal`.
4. **Page outlines** — for each key page or template, a bulleted section list in order, each with a short note on its job.
5. **Open questions / next steps** — anything unresolved, plus redirects for redesigns.

Stay at the structure level: no CSS, color values, component markup or polished copy. Placeholder labels are fine. Those belong to the design-system, layout, copywriting and component work that follows, which this plan feeds into.
