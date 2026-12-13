
# Design Inspiration & Reference Research

## Purpose
Collect real, current UI references for a project, extract the *patterns* that make them work, and turn those into a direction that is distinctive rather than copied. This sits between discovery (what we're building and for whom) and the visual, layout and component work. It works for any project type, industry or region.

Use it whenever the user asks for inspiration, references, a moodboard, "what are others doing", "show me examples of X", competitor UI, or wants a design that "doesn't look like every other site".

## 1. Frame the search before searching
Pull from what the user already said or from discovery output; ask only what is missing (1-2 questions max), otherwise state assumptions and go.
- **What** — the screen or surface (landing hero, pricing page, dashboard, onboarding, mobile checkout, empty state, nav, footer).
- **Who and what tone** — audience and 3-5 mood words (e.g. "trustworthy, warm, technical, Caribbean, premium").
- **Industry and competitors** — the category to study, plus 1-2 *adjacent* industries to borrow from (fresh ideas come from outside the category).
- **Constraints** — platform (web, iOS, Android, TV), brand colors already fixed, accessibility needs, build stack.

## 2. Where to look (pick by need)
Use several sources: concept shots and shipped products look very different.

| Need | Sources |
|---|---|
| Visual exploration, concept shots, style trends | Dribbble, Behance, Pinterest, Muzli |
| Real, shipped websites (award-level craft) | Awwwards, Godly, SiteInspire, Httpster, Minimal Gallery, CSS Design Awards |
| Landing pages and section patterns | Land-book, Lapa Ninja, Landingfolio, One Page Love, SaaS Landing Page |
| Real app screens and full flows (web + mobile) | Mobbin, Refero, Page Flows, Screenlane, UI Sources |
| Specific components | Collect UI, UI Garage, Component Gallery |
| Motion and interaction | Codrops, Awwwards ("animation" filters), Dribbble motion shots |
| Competitors | Their live sites, visited directly |

Rule of thumb: Dribbble/Behance for *mood and visual language*; Mobbin/Refero/Page Flows for *how real products solve the UX*; Awwwards/Godly for *what's genuinely fresh on the live web*.

## 3. How to gather
- Start with WebSearch (e.g. `dribbble fintech dashboard dark`, `behance caribbean tourism website`, `site:mobbin.com onboarding`) to find gallery and shot URLs, then WebFetch the pages to read titles, authors, tags and descriptions.
- Many galleries render with JavaScript or block fetching. If a fetch comes back empty or refused, open the page in an available browser instead, and take screenshots only for your own analysis. If neither works, say which site couldn't be reached and use the others; never use mirrors or caches to get around a block.
- Use the site's own filters (color, category, "popular this month") and search by *pattern* not just industry ("bento grid", "split hero", "sticky pricing toggle").
- Aim for **8-15 strong references** across at least 3 sources, covering both concept and shipped work. Quality over volume; drop anything generic.
- Prefer recent work (last ~18 months) unless the user wants a timeless or retro look.

## 4. Respect the work
- Link to every reference and credit the designer or studio by name as shown on the page.
- Do **not** download others' images into deliverables, decks or code, and do not rebuild a specific shot or site pixel-for-pixel. Describe it in your own words; the link is how the user sees it.
- Never take logos, illustrations, photos, icons or copy from a reference. Borrow principles (layout logic, hierarchy, interaction idea), not assets.
- Note that concept shots on Dribbble/Behance are often unshipped and may ignore accessibility or real content; flag this.

## 5. Analyze each reference
For every reference, capture a compact note:
- **Link + credit + source**
- **Why it's here** (one line)
- **Layout** — grid, density, hero structure, section rhythm
- **Type** — classification and pairing (e.g. "geometric sans display + humanist body"), scale contrast
- **Color** — palette character (e.g. "near-black, one acid-green accent"), not hex-copying the whole palette
- **Signature move** — the one detail that makes it memorable
- **Caution** — contrast issues, unreadable text, concept-only, trend that will date fast

## 6. Synthesize patterns, then diverge
This step is what makes the result unique instead of a remix.
1. **Common patterns** — what most references share. These are the category conventions users expect; keep the useful ones.
2. **Cliches to avoid** — what *everyone* is doing that would make the project blend in (e.g. purple gradient + 3D blob hero, generic bento grid, stock-illustration people).
3. **Steal-worthy ideas** — 3-5 specific principles worth adapting, each tied to the reference it came from.
4. **Unique angle** — propose 2-3 distinct directions that combine conventions with something specific to *this* brand: its place, audience, product material, history or voice (e.g. local textures, cultural color references, the product's own data as the hero visual). Give each a name, 3 mood words, and a one-paragraph description.
5. Recommend one direction and say why.

## 7. Output format
Deliver as a reference board the user can keep and revisit (a doc or design artifact, or a reply if they want it quick):
1. **Brief** — what was searched for and the assumptions made
2. **Reference board** — the notes from section 5, grouped by theme (e.g. Heroes, Navigation, Color & type, Interaction)
3. **Pattern synthesis** — conventions, cliches, steal-worthy ideas
4. **Directions** — the 2-3 options with the recommended one marked
5. **Handoff** — concrete inputs for the next skills (below)

Keep links clickable and the board scannable; no long essays per reference.

## 8. Handoff to the other skills
End with short, specific inputs each downstream skill can use directly:
- **discovery-and-information-architecture** — page and flow patterns seen in real products worth adopting (e.g. "pricing on its own top-level page, comparison table below the fold").
- **wireframing-and-layout-architecture** — layout patterns, section order and grid ideas from the chosen direction.
- **visual-system-and-design-tokens** — palette *character*, type pairing direction, radius and elevation feel, spacing density. Tokens must still pass WCAG contrast; adjust rather than copy.
- **component-and-form-engineering** — standout components or interactions to build (with reference links), plus their required states.
- **copywriting-and-microcopy** — tone observed in strong references and the voice the chosen direction implies.

## Quality checklist
- [ ] 8-15 references, at least 3 sources, mix of concept and shipped work
- [ ] Every reference linked and credited; no copied assets
- [ ] Cliches explicitly named, not just patterns
- [ ] At least one direction that could only belong to this brand
- [ ] Accessibility concerns flagged
- [ ] Handoff notes written for all five downstream skills
