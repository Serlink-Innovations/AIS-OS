
# 02. Copywriting & Microcopy

## Purpose
Write clear, scannable, high-converting copy grounded in eye-tracking and usability research. People scan before they read, decide in seconds whether a page is for them, and abandon forms that confuse them — so every word either moves the reader toward their goal or gets cut.

## Step 0: Voice and audience
Copy that fits nobody converts nobody, so settle these before drafting:
- **Audience:** who reads this, what they want, what they're worried about, and where they are (region and market shape vocabulary, spelling, currency and cultural references).
- **Voice:** 3 adjectives for the brand (e.g. "confident, plain-spoken, warm") plus one thing it is *not* (e.g. "not salesy").
- **Goal:** the single action this page or screen should drive.

These principles hold for any industry, market or language. What changes is the vocabulary, the examples, formats (dates, currency, phone numbers) and how formal the audience expects you to be. When writing in another language, follow that language's own conventions rather than translating English patterns word for word.

Take these from the conversation, an existing site, brand notes or the project's files first, and only for the business this copy is actually for — don't carry details over from other projects or companies. If they're missing and the copy is substantial (a full page or more), ask one short question; for a small string, make a sensible assumption and state it in one line. Keep the voice consistent across every string — a friendly homepage with robotic error messages feels like two different companies.

## Core rules
- **Front-load:** put the core takeaway in the first 2 sentences of any block and the first 2–3 words of headings and bullets, because scanners read the start of lines and skip the rest.
- **Chunk:** paragraphs of 2–3 lines, descriptive subheadings, one idea per bullet.
- **Specific over clever:** concrete benefits, numbers and outcomes beat slogans. Readers skip hype-heavy lines the way they skip banner ads.
- **Action-driven CTAs:** verb + outcome ("Get my free quote", "Start free trial", "Book a call"), not "Submit", "Click here" or "Learn more". The label should finish the sentence "I want to…".
- **Reader's language:** use the words customers use, not internal jargon. Say "you" more than "we".
- **Reduce anxiety near commitment:** next to CTAs and forms, answer the worry in a few words ("No card needed", "Takes 2 minutes", "We reply within 1 business day").
- **Honest claims:** don't invent stats, testimonials, client names, guarantees or awards — fake proof destroys trust when it's spotted. Leave a clearly marked placeholder like `[client result — add real figure]` instead.

## Microcopy by element
| Element | Do |
|---|---|
| Buttons | Verb + outcome, 1–4 words, consistent casing. Destructive actions name the thing: "Delete project", not "OK". |
| Form labels | Short noun above the field ("Work email"); never rely on placeholder text as the label, since it disappears on typing. Mark optional fields when most are required. |
| Helper text | Say what's expected before the error happens ("8+ characters, including a number"). |
| Error messages | What went wrong + how to fix it, in neutral language. No blame, no bare codes, no "Invalid input". |
| Success / confirmation | Confirm what happened and what comes next ("Message sent. We'll reply by email within 1 business day."). |
| Empty states | Explain why it's empty and give the one action that fills it. |
| Tooltips | One sentence answering "what does this mean?"; never hide essential info only in a tooltip. |
| Onboarding | One idea per step, lead with the user's benefit, let them skip. |
| 404 / error pages | Own it lightly, then route them: search, home, or the most likely destination. |
| Transactional emails | Subject says what it is; first line says what to do; one primary link. |
| Loading / progress | Say what's happening if it takes more than a couple of seconds. |

## Before / after
- Hero (software): "Innovative Solutions for a Digital World" → "Send invoices in minutes and see who still owes you."
- Hero (local business): "Welcome to Our Bakery" → "Fresh bread every morning. Order by 8 pm, pick up from 7 am."
- CTA (services): "Submit" → "Get my free quote"
- CTA (nonprofit): "Donate" → "Start a monthly gift"
- Error: "Invalid input." → "Enter an email address like name@example.com."
- Empty state: "No data." → "No projects yet. Create your first project to start tracking work."
- Confirmation: "Success!" → "You're booked for Tuesday at 10:00. A calendar invite is on its way."
- Section header: "Our Services" → "How we can help"

The pattern in each: vague → specific, about us → about the reader, dead end → next step.

## Workflow
1. Settle voice, audience and goal (Step 0).
2. For a page: draft the hero headline (value proposition) + subheadline (how it works / who it's for) + primary CTA.
3. Write section headers that tell the whole story if someone reads only the headings.
4. Draft body copy, then primary/secondary CTA pairs with an anxiety-reducer near each.
5. Write every microcopy state the page needs: labels, helper text, errors, success, empty states.
6. Edit pass: cut about 20%, check every heading and bullet front-loads, read each CTA as "I want to…".

When asked to *review or rewrite* existing copy, show the original and the revision side by side with a one-line reason for each change, so the user can accept or reject each one.

## Output format (token-efficient handoff)
Group copy by page section or screen using Markdown headings and bullets. Label each string by element (Headline, Subhead, CTA, Error, etc.) so it can drop straight into a build. Mark any placeholders that need real data. Leave out layout specs and styling — those belong to the layout and design-token skills.
