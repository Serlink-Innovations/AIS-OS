---
name: marketing-playbook
description: Use when Kaleb wants more leads or clients, a marketing plan, positioning, an offer or package, website or sales copy, social posts, a lead magnet or scorecard, cold outreach emails, or a diagnosis of why marketing is not working. Also use for "how do I get my next 10 clients".
argument-hint: "[stage 1-7 | diagnose | outreach <lead>]"
three-ms-attribution: |
  Adapted from The Three Ms of AI(TM) (c) 2026 Nate Herk.
---

# Marketing Playbook

Built from Obviously Awesome (Dunford), $100M Offers (Hormozi), Building a StoryBrand (Miller), Made to Stick (Heath), Contagious (Berger), Scorecard Marketing (Priestley) and Predictable Revenue (Ross and Tyler). Input: `$ARGUMENTS`, or the need from the conversation.

The stages form one pipeline. A great email about an unclear offer to the wrong people fails. Fix the earliest weak stage first.

| Stage | Question | Read |
|---|---|---|
| 1. Position | Who is this for, instead of what, why us? | references/1-positioning.md |
| 2. Offer | What exactly do they get, why is it worth it? | references/2-offer.md |
| 3. Message | Can a stranger understand and remember it? | references/3-message.md |
| 4. Capture | How does interest become a named lead? | references/4-scorecard.md |
| 5. Attract | What gets noticed and passed on? | references/5-content.md |
| 6. Reach out | How do we start conversations on purpose? | references/6-outbound.md |
| 7. Sell and measure | Are leads becoming money? | references/7-sell-and-measure.md |

Read only the stages in play.

## Serlink defaults (do not re-ask)

- Business: Serlink Innovations Ltd., SMEs in Trinidad and Tobago. Web and app development, ERPNext setup, configuration, customization, training. ERPNext is the priority.
- Goal: 10 clients (extended to 2027-01-31). Read `memory` entries `client-goal-status` and `december-focus` before planning outreach. In December only RRINC and SYLENG are active; other leads wait until 2027-01-04.
- Context pages: `context/about-business.md`, `context/priorities.md`. Prices: `references/erpnext-services.json` and the pricing doc. Never quote from memory.
- Capacity: business work before 6 PM weekdays. Hands-on client work on weekends only. Frame it as low-disruption for the client. Never say why.
- Not VAT registered. Quote no tax. Watch the TTD 600k rolling sales threshold.
- Hardware is a pass-through, not part of service offers.
- Brand: read `brand/README.md` before anything client-facing. Black, blue #224C8D, white. Logo and watermark on PDFs.

## Start

1. **Find what exists** first: the context pages, `context/marketing.md` if saved, `brainstorms/`, website, past proposals under `~/.serlink/proposals/`. Ask only for gaps, five questions max.
2. **Diagnose.** Name the weakest stage with evidence, then start there.

| Symptom | Stage |
|---|---|
| "What exactly do you do?" or compared to the wrong things | 1 |
| Interest, then "too expensive" or "let me think" | 2, then 7 |
| Visitors leave; referrals cannot describe you | 3 |
| Traffic, no enquiries | 4 |
| Nobody sees or shares anything | 5 |
| Waiting on referrals, empty pipeline | 6 |
| Leads go quiet | 7 |

## How to run it

- One stage at a time. Finish it, check the stage's "Done when" list, show Kaleb, then move on. For a single deliverable (one email), write it and flag any assumed upstream input in one or two lines.
- Deliver finished work (headline, offer sheet, posts, emails), not advice about it.
- Save decisions to `context/marketing.md` (template below). Confirmed facts only. Log real decisions in `decisions/log.md`.
- Label drafts as hypotheses. Give each a test and a number that would prove it wrong.
- Fit the plan to his hours. One capture asset and one channel beats five half-run ones.
- Few clients so far: keep positioning loose, over-deliver, collect proof (with permission), revisit stage 1 after about ten clients.
- Default Shift: ask where AI can do the repeat work (list building, drafts, follow-up tracking). Link wins to the next `/level-up`.

## Tensions between the books

| Tension | Resolution |
|---|---|
| Volume email vs "cold calling is dead" | Small researched email batches. Phone only people who replied or finished a scorecard. |
| Urgency and big promises vs trust | Scarcity, deadlines, guarantees only when literally true and honoured. |
| Positioning needs happy customers vs pick a market and commit | Test one niche for 8-12 weeks, then position from who bought. |
| Paid referrals vs goodwill | Recognition and good service first. Test any reward. |
| Clarity vs surprise | Clarity on websites and offers. Surprise in hooks, pointing back to the core. |

## Hard rules

- **Draft only.** Show every email, post, or message as a draft. Send, post, and publish nothing without his explicit go. Match `references/voice.md`: casual but professional, short sentences, no em dashes.
- **Clients only see sales@serlink.tech.** Never aios@. Company contact info@ as per brand kit.
- No invented testimonials, clients, numbers, awards, countdowns, or "only 3 spots left". Scarcity is his real capacity.
- No guarantee he cannot afford. Show the arithmetic.
- Results claims need a source he could show a sceptical buyer.
- Outreach follows `references/6-outbound.md`: honest sender, opt-out honoured, warm-up volume, check recipient country rules.
- Website work follows the `web-design-guidelines` gates. Approvals before build.
- Book numbers are the authors' examples, not promises. Look up current platform rules and benchmarks.
- Client files stay in `~/.serlink/proposals/`, never in the repo or `brainstorms/`.

## context/marketing.md template

```
# Marketing context - Serlink   (updated <date>)
Goal and capacity: clients target, hours/week, budget, client lifetime value
1 Position: alternatives | unique attributes | value + proof | best-fit customer | category
2 Offer: dream outcome | deliverables | price | bonuses | guarantee | real limits
3 Message: one-liner | BrandScript | direct CTA | transitional CTA
4 Capture: asset, link, conversion numbers
5 Content: themes, triggers, cadence, what performed
6 Outbound: ICP, sequence, reply and meeting rates
7 Pipeline: stage counts, win rate, sales cycle
Open hypotheses and how each is tested
```
