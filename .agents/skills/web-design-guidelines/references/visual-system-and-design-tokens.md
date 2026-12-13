
# 03. Visual System & Design Tokens

## Purpose
Establish a compact, reusable set of visual variables so downstream layout and component steps reference semantic tokens rather than raw values.

## Core Rules
- **Intentional Color Palette:** Define 1 primary brand color, neutral background/surface/text shades, and 1 high-contrast accent color for CTAs.
- **WCAG Contrast Compliance:** Enforce at least a **4.5:1** contrast ratio for normal text and **3:1** for large text and UI boundaries.
- **Modular Type Scale:** Define a clear hierarchy (`--text-xs` through `--text-4xl`), comfortable body size (`16px` / `1rem` minimum), `1.5` body line-height, and `60–75ch` max measure.
- **4px/8px Spacing Scale:** Use consistent spacing increments (`4px, 8px, 16px, 24px, 32px, 48px, 64px`) to enforce visual rhythm and whitespace.

## Output Format (Token-Efficient Handoff)
Output a concise `:root` CSS custom properties block or compact JSON token map covering colors, typography, spacing, border-radius, and elevation.
