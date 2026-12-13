
# 05. Component & Form Engineering

## Purpose
Turn a layout and a visual system into working, accessible, production-ready components. Forms are where visitors convert, so they get extra care: every extra field, unclear error or silent submit button costs completions.

This is the fifth step in the web-project series (discovery → wireframing → visual system → copywriting → components). Reuse what earlier steps produced rather than reinventing it.

## Workflow
1. **Find the tokens and stack.** Look for existing design tokens (CSS custom properties, a Tailwind config, a theme file) and the project's framework. Use them. If none exist, define a small `:root` token block at the top of your output (color, spacing, radius, font, focus ring) so values aren't hard-coded throughout. Match the project's stack; with no project to match, default to semantic HTML + CSS custom properties + minimal vanilla JS.
2. **Start from semantic HTML.** Use native elements (`<button>`, `<a>`, `<nav>`, `<form>`, `<label>`, `<fieldset>`, `<dialog>`, `<details>`) before reaching for ARIA. Native elements bring keyboard support and screen-reader meaning for free; ARIA only patches what HTML can't express.
3. **Add every state** (see below), then behaviour, then styling.
4. **Self-check** against the checklist at the end before handing off.

## Forms
- **Ask for less.** Include only fields the business truly needs now; every optional field lowers completion. Mark the rare optional field "(optional)" rather than starring every required one.
- **Single column**, labels above inputs, logical top-to-bottom order.
- **Visible `<label for>` on every input.** Placeholders are hints only — they vanish while typing and often fail contrast.
- **Help the browser help the user:** correct `type` (`email`, `tel`, `url`, `number`), `autocomplete` tokens (`name`, `email`, `tel`, `organization`, `street-address`…), and `inputmode` where relevant.
- **Validate kindly.** Validate on blur or submit, not on every keystroke. On error set `aria-invalid="true"`, link the message with `aria-describedby`, and write messages that say how to fix it ("Enter an email like name@example.com"), not just "Invalid".
- **On submit with errors,** move focus to the first invalid field (or to an error summary for long forms) so keyboard and screen-reader users know what happened.
- **Async submit:** disable the button and show a loading label/spinner immediately, prevent double submits, then announce success or failure in an `aria-live="polite"` region. Never leave the user guessing whether it sent.
- Group related radios/checkboxes in `<fieldset>` + `<legend>`.

## Navigation
- Wrap in `<nav aria-label="Main">`; mark the current page with `aria-current="page"`.
- Mobile menu toggle is a real `<button>` with `aria-expanded` and `aria-controls`; update `aria-expanded` when it opens and closes.
- Escape closes open menus and returns focus to the toggle; tab order follows visual order.
- Include a "Skip to main content" link as the first focusable element on full pages.
- Keep the primary CTA visible in the bar on desktop and reachable without scrolling the menu on mobile.

## States (every interactive element)
Style `:hover`, `:focus-visible`, `:active`, `:disabled` / `aria-disabled`, loading, and error/success where relevant.
- Never remove focus outlines without a clearly visible replacement (≥3:1 contrast against its surroundings).
- Give feedback within 100 ms: short transitions (~100–200 ms) on colour/transform only, not layout properties.
- Respect `prefers-reduced-motion` by disabling non-essential animation.
- Touch targets at least 44×44 px.
- Don't rely on colour alone for state — pair it with an icon, text or border change.

## Conversion details
- Put trust signals (testimonials, ratings, security/guarantee notes, client logos) right next to high-friction decisions: the submit button, pricing cards, checkout.
- Use only real proof the user has supplied. When you don't have it, insert an obviously marked placeholder (`[Client testimonial — replace before launch]`) rather than inventing quotes, ratings, client names, prices or stats. Made-up social proof can ship by accident and misleads visitors.
- One primary CTA per view; secondary actions look secondary.
- Button labels state the outcome ("Get my free quote"), not "Submit". Leave final wording to the copywriting skill if it's in play.

## Other common components
- **Modals:** prefer `<dialog>` with `showModal()`; trap focus inside, close on Escape, return focus to the opener.
- **Tabs:** `role="tablist"`/`tab`/`tabpanel`, `aria-selected`, arrow-key navigation between tabs.
- **Accordions:** `<details>/<summary>`, or a `<button aria-expanded>` controlling a region.

## Output format
- Deliver modular, copy-paste-ready code: markup, then styles, then script, each referencing tokens (`var(--color-primary)`), not raw values. That includes "obvious" ones like white text on buttons and hover tints, which are the first to break when a theme or dark mode changes.
- Keep JS minimal and progressive: the form should still submit and links still work if JS fails.
- Follow the code with a short note (3–5 bullets max) listing assumptions made (stack, endpoint, required fields) and anything the user must wire up. No long prose explanations.

## Example (compact field pattern)
```html
<div class="field">
  <label for="email">Work email</label>
  <input id="email" name="email" type="email" autocomplete="email" required
         aria-describedby="email-error">
  <p id="email-error" class="field__error" hidden>Enter an email like name@company.com</p>
</div>
```
```css
.field__error { color: var(--color-danger); font-size: var(--text-sm); }
input[aria-invalid="true"] { border-color: var(--color-danger); }
input:focus-visible { outline: 3px solid var(--color-focus); outline-offset: 2px; }
```

## Pre-handoff checklist
- [ ] Every input has a visible label; correct `type` and `autocomplete`
- [ ] Errors use `aria-invalid` + `aria-describedby`, and focus moves to the first error
- [ ] Submit shows loading, blocks double submits, announces result via `aria-live`
- [ ] All interactive elements reachable and operable by keyboard, with a visible focus style
- [ ] Nav toggle updates `aria-expanded`; Escape closes menus/modals
- [ ] Tokens used instead of hard-coded values; reduced motion respected
- [ ] Touch targets ≥ 44 px; state never shown by colour alone
- [ ] No invented testimonials, ratings, prices or stats — real content or marked placeholders only
