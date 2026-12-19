---
name: shilpa
description: Run every design job through the installed design plugins in a fixed order, so screens look made, not generated - pick the lane (our Spatial tools and sites, a fresh site, a React app or dashboard, one component, a motion figure), build with the right plugin (Hallmark themes, Astryx components and templates, 21st components, Hairline line figures), then gate the result (Hallmark sloplint, the unslop audit, impeccable critique, the house rules) and preview it before it goes live. Use whenever building, redesigning, restyling, auditing or polishing any website, landing page, web app, dashboard, admin panel, component, empty state, hero or illustration, and whenever the user names Hallmark, Astryx, Hairline, unslop, 21st or "the design flow".
---

# Shilpa: the design flow

*Shilpa* (शिल्प) is craft: the Shilpa Shastras are India's old texts on
design, proportion and form. This skill is the conductor; the plugins are the
players. It never designs by itself: it picks which plugin does each part,
in which order, and what overrules what.

| Plugin | What it is for here | How to call it |
| --- | --- | --- |
| **Hallmark** (Nutlope, v2) | Fresh pages: deals 3 of 50 themes, builds hero-first, lints at 8 widths, fresh-eye review | `/hallmark:hallmark <prompt>`, `… redesign <path>`, `… audit <path>`; lint: `node <hallmark>/scripts/sloplint.mjs <file> --render` |
| **Astryx** (Meta) | React 19 apps, dashboards, admin, forms: 150+ accessible components, templates, themes as CSS variables | `astryx build "<idea>"` → `astryx template <name> <path>` → `astryx component <Name>`; skill `astryx` |
| **21st** (21st.dev MCP) | One component or section that real interfaces already solved (command palette, pricing table, date picker) | skill `21st-ui-reference`; MCP server `21st` (`search`, `get_component`, `get_inspiration`) |
| **Hairline** (lucasmarkes) | Motion that explains: isometric line figures that answer the pointer (heroes, empty states, feature figures) | `npm i @lucasmarkes/hairline`; new figure `/hairline-create <idea>`; from an SVG `/hairline-adopt <file.svg>` |
| **unslop** (0design) | The audit: 37 machine checks plus a pinned rule canon (56 rules); writes fix plans, changes no code | `/unslop:audit` (`quick`, `deep`, `<area>`); fixes: `unslop execute <plan>` |
| **impeccable** + **frontend-design** | Taste and critique: modes (Persuade, Operate, Read, Experience), the craft floor | `/impeccable critique|polish|animate <target>` |

## 0. Read before choosing

1. The house rules: the user's global instructions (CLAUDE.md: for Vayu,
   the Spatial look, a house standard for navigation and buttons, rounded
   corners, a caret only in fields, true dark on phones, search and sort on
   lists...), `~/.config/vishvakarma/shilpa.toml` if it exists (`standard`:
   the project whose dock, buttons and motion every site copies; `ours`: the
   projects that wear the house look), and the project's own `CLAUDE.md`,
   `DESIGN.md`, tokens and stack. The house rules in full (dock and motion,
   corners, caret, true dark, search and sort, pickers) are in
   [`references/house-rules.md`](references/house-rules.md).
2. Who the screen is for: one of **ours** (a project in `ours`, a Vayu tool
   or its site), **a product or a client's** (it has, or gets, its own
   look), or **new with no house style**.
3. What the visitor does there (impeccable's mode): Persuade, Operate, Read
   or Experience.

## 1. Pick the lane

The first match wins. Say which lane you took, in one line, before building.

| # | When | Lane | Lead plugin |
| --- | --- | --- | --- |
| A | Our own tool, site or app | **Spatial, locked** | Hallmark builds inside the locked system: never deals a theme |
| B | A new website or landing page with no house style | **Dealt theme** | Hallmark deals 3 themes; show the user the 3 pictures first (mock options first) |
| C | A React app, dashboard, admin panel, settings, forms | **System app** | Astryx (a new app, or an app that already uses it); an app on another stack keeps its stack unless the user asks for Astryx |
| D | One component or section inside any lane | **Borrowed component** | 21st: research, pick, adapt to the project's tokens |
| E | A hero figure, empty state, or "how it works" picture that should move | **Line figure** | Hairline: a stock figure, or `hairline-create` for a new one |
| M | Motion: a transition, a micro-interaction, a sequence, or motion that janks | **Motion** | `animate` and `choreograph` (Emil Kowalski's), `animation-performance` for jank, `animate-expo` on phones; within the house motion rules |
| F | A page whose point is what happens as you scroll (a scroll film, layered parallax, a route that draws itself) | **Scroll moment** | `scrolltide-ai-studio`: starts from a real shipped build, checks screenshots at 0-100% scroll |
| G | An explainer, a diagram, how something works | **Explain** | `diagram-design` for editorial diagrams; `visualize` for an interactive model or a step-through lesson |

**Open creative choices** in any lane (a name, a concept, a layout, a
palette, a headline) go through `antialgorithm` first: it names the first,
most average pick and moves away from it for a reason taken from the project.
It never overrides a choice the user or the house rules already made.

Lanes stack: a Lane C dashboard can take a Lane D command palette and a Lane
E empty state; a Lane A site can take a Lane E hero.

### Lane A: our Spatial screens

- Make sure the project has a `DESIGN.md` that states the Spatial system
  (graphite glass, near-white "where you are", colour only for meaning, very
  round, the house standard's dock and `glide()`, slow-in slow-out 1 s motion) and
  the **Decisions** block below. Hallmark treats a root `DESIGN.md` as a
  locked system that overrides its themes; unslop treats documented decisions
  as settled (its Hard Rule 6). Without it, both will fight the house look.
- Copy the dock, pills and `glide()` from the house standard (`standard` in
  shilpa.toml: its stylesheet and script), never redraw them.
- A dashboard or admin app keeps the left pane, not the dock.

### Lane B: a dealt theme

- `/hallmark:hallmark <prompt>`. Answer its one question with real material
  (screenshots of the product, real numbers, the user's own photos). Never
  invented numbers, quotes or logos: that is the Floor and our rule too.
- Show the three dealt themes as a local HTML page (xdg-open) and let the
  user pick, unless they said "go ahead".
- The house rules still hold above any theme: rounded corners, the caret
  rule, the bottom dock for a website's navigation.

### Lane C: an Astryx app

- `astryx build "<what the page is for>"` names the template; scaffold it
  with `astryx template`; read every component with `astryx component <Name>`
  before using it. No raw `<div>`, no hard-coded hex or px: a component or a
  token.
- Theme it as CSS custom properties (start from `theme-neutral` or `stone`
  and override toward the project's palette); never swizzle (eject) a
  component when a theme override does the job.
- Our rules on top: search + sort on every list (server-side when
  paginated), the custom date picker, true dark on phones, the left pane.

### Lane D: a borrowed component

1. `21st-ui-reference`: how do real interfaces solve this? Cite 2-3.
2. MCP `search` → `get_component` for the best fit (generation needs 21st
   AI access; without it, adapt the code yourself).
3. Adapt it to the project: its tokens, its components (Astryx's in Lane C),
   its motion curve. Never paste a component with its own palette, its own
   radius scale or its own easing.

### Lane E: a line figure

- A stock figure first (33 of them: `terrain`, `riffle`, `exploded`,
  `branches`, `terminal`, `hub`, `relay`…). Pick by what it means, not looks.
- A new one: `/hairline-create <idea>` (it offers concepts, builds one file,
  checks it in a browser); from an existing SVG logo or icon:
  `/hairline-adopt <file.svg>`.
- Theme it with the `--hairline-*` variables mapped to the page's tokens;
  `--hairline-plate` must equal the background under it. On Spatial pages:
  plate = the glass's tint, `hi` near-white, no colour unless it means
  something.
- Never on our tools' own screens where the user works (Operate mode): line
  figures are for Persuade and Experience pages and empty states.

## 2. Build order

1. Tokens first (the project's, Hallmark's `tokens.css`, or an Astryx
   theme). Nothing past the token block holds a literal colour or font.
2. The hero (or the main screen) alone; lint it before building the rest.
3. The rest of the page; components from Lane D; figures from Lane E.
4. Every control in all its states (hover, focus-visible, active, disabled,
   loading, empty, error, success); reduced motion honoured.

## 3. The gates, in order

Run them in this order: cheap and mechanical first, taste last. Fix between
gates; don't stack findings.

| Gate | Command | Passes when |
| --- | --- | --- |
| 1. Lint | `node <hallmark>/scripts/sloplint.mjs <files> --render` (or `--url http://localhost:<port>/<route>`) | 0 FAIL; every REFLEX fixed or waived on the record |
| 2. Audit | `/unslop:audit` (`quick` for one page) | canon pinned and verified; every finding fixed via its plan, or answered by a Decision |
| 3. Critique | `/impeccable critique <target>`, plus `web-design-guidelines` (Vercel's interface rules) | no open high-severity finding |
| 4. House rules | `references/house-rules.md` against every screen, the ten interaction rules one by one (main button spot, labels above inputs, errors that explain the fix, scroll kept, progress shown, selected states, destructive actions apart, empty states that teach, disabled buttons that explain, readable line length) | every rule holds on every screen |
| 5. Look | screenshots at phone, laptop and wide; light and dark | you looked, at the real sizes |
| 6. Big work | `agni-pariksha` | every reviewer and the tester green on one commit |

Never report a gate you didn't run as passed. unslop without its canon
issues no pass: say so.

## 4. When the plugins and the house disagree

**The user's rules win, then the project's DESIGN.md, then the plugin.** Record
every overrule where the plugin will see it, so the next run doesn't flag it
again:

- Hallmark: a `waive <gate>: <reason>` line in the stamp at the top of the CSS.
- unslop: the project's `DESIGN.md` Decisions block (Hard Rule 6), or an
  `unslop-ignore` comment on the line.

Known conflicts, already decided:

| Plugin says | House says | Decision |
| --- | --- | --- |
| unslop G-5: UI motion over 300 ms is slop | Fluid motion: `cubic-bezier(.65,0,.35,1)` at 1 s for the dock, the lens, names opening | 1 s for navigation, the gliding lens and names that open; button feedback, menus and toggles stay under 300 ms |
| Hallmark deals a theme | Our tools are Spatial | Lane A: DESIGN.md locks Spatial; no theme is dealt |
| Hallmark / unslop flag glass and blur | Spatial is graphite glass | Glass is tinted, never live-blurred in the page; `backdrop-filter` only on what floats (dock, menus, dialogs) |
| Astryx theme defaults | Every corner rounded, Title Case titles | Override radius and type tokens in the theme, never `border-radius: 0` on a visible corner |

The Decisions block for a project's `DESIGN.md`:

```markdown
## Decisions (owner: <the user>; plugins: treat as settled)

- Motion: navigation, the dock's gliding lens and names that open use
  cubic-bezier(.65,0,.35,1) at 1 s; control feedback stays under 300 ms.
- Look: Spatial (graphite glass, near-white "where you are", colour only for
  meaning: red danger, green done, yellow waiting, peach look here).
- Blur: only on what floats over content (dock, menus, dialogs).
- Corners: every visible corner is rounded.
- Caret: only in real fields; everything else is read-only.
```

## 5. Hand over

1. Preview on a local server and open it with `xdg-open`; never push a site
   live before the user says OK.
2. Say, in a few lines: the lane, the theme or system, which plugins built
   what, each gate's result (with any waiver and its reason), and what is
   still a stand-in (photos, numbers the user has to give).
3. A measurable win (a page that went from 14 unslop findings to 0, a
   Lighthouse score) goes to Kīrti when it is installed, per the global rules.

## Never

- Deal a Hallmark theme on one of our own tools.
- Mix systems on one screen (an Astryx app with a pasted 21st component that
  keeps its own palette, a Hairline figure with a plate that doesn't match).
- Invent a metric, testimonial, logo or quote to fill a section.
- Let `unslop execute` or `hallmark redesign` run on a repo without the user
  naming it: both change code.
- Install more design plugins mid-job; use the ones here.
