---
paths:
  - "**/*.{tsx,jsx,ts,js,css}"
  - "**/package.json"
---

# Astryx rules (pack: astryx)

This project builds its UI with Astryx (Meta's design system). Its own version answers every
`astryx` command run inside it.

- First time here: if CLAUDE.md or AGENTS.md has no Astryx block, run `npx astryx init` (it writes the
  project's guide); then follow that guide over anything general.
- A new page starts from a template: `astryx build "<what the page is for>"`, then
  `astryx template <name> <path>`; keep the template's frame, gap and padding.
- Read a component before using it: `astryx component <Name>` (text in `label`, booleans `is…`/`has…`,
  inputs take `value` + `onChange`). `astryx search` for anything else; never guess props.
- No raw `<div>`/`<span>` layout, imported CSS or hard-coded `#hex`/`px` where a component or token
  exists. Theme through CSS custom properties (a theme package or overrides), never by forking a
  component; `swizzle` only when an override can't do it.
- Keep `@astryxdesign/cli` at the same version as `@astryxdesign/core` (pinned exactly when Core is).
- Build the project before calling a page done.
