---
paths:
  - "**/*.{html,htm,css,scss,jsx,tsx,vue,svelte,astro}"
---

# Web rules (pack: web)

Design work goes through `shilpa`; speed through `vega`; a launch through `vidhi`.

**Accessibility (WCAG 2.2 AA, the legal floor in the EU since June 2025):**
- Every control is reachable and usable by keyboard, in a logical order; focus is always visible
  (`:focus-visible`) and never hidden behind sticky headers (2.4.11).
- Real elements first: `<button>` for actions, `<a href>` for navigation, `<label for>` on every
  field; ARIA only when no element does the job.
- Text contrast ≥ 4.5:1 (3:1 for large text and UI parts); never colour alone to carry meaning.
- Targets at least 24 × 24 CSS px (2.5.8); no drag-only actions (2.5.7).
- Images have `alt` (empty for decoration); video has captions; motion respects
  `prefers-reduced-motion`.
- Errors are named in text next to the field and announced (`aria-describedby`, `aria-live`).

**Speed (Core Web Vitals, at the 75th percentile of real users):**
- LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1. Size images (`width`/`height`), lazy-load below the fold,
  `fetchpriority="high"` on the LCP image, self-host fonts, defer third-party scripts.

**Every screen:** the ten interaction rules (shilpa's house rules): main button in one spot, labels
above inputs, errors that say the fix, scroll kept, progress shown, clear selected states,
destructive actions apart, empty states that teach, disabled buttons that say why, ≈ 65ch lines.

**Forms and data:** validate on the server too; never trust the client. Paginated lists search and
sort on the server.
