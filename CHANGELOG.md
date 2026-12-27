# Changelog

Newest first. Releases are tags (`vX.Y.Z`) with `VERSION` in vishvakarma/__init__.py.

## v0.26.0 -- 2026-12-27

- **nikaṣa**, a new skill (निकष, the goldsmith's touchstone): the gate before anything goes out. A repo's `nikasha.toml`
  lists its checks and speed budgets; `nikasha.py run` measures them against the last release, the fault, soak, restart
  and upgrade trials are in `references/trials.md`, agni-pariksha's panel must be green on the same commit, and a pass is
  remembered by commit. Vayu's pre-push hook refuses a `v*` tag that never passed. No published skill did this: the ones
  found are checklists that measure nothing.
  Reviewed by its own panel before this release: a repository git can't read is not clean, a reading is the one number on
  the last line, unknown tables are refused, a pass written by another worktree meanwhile stays.

## v0.25.0 -- 2026-12-24

- **prastāva**, a new skill: proposal and cold outreach mails that get replies (a freelancer answering a posted
  project or job, a pitch to a client). One mail per recipient, tailored to their post and their business, on an
  evidence-based skeleton (subject 3-5 words, body 90-130 plain words, the first line about them, one or two proofs with
  links, a small first step, one interest question, "Thanks,"), a checklist, a test to yourself before sending, and one
  or two follow-ups. `references/research.md` holds the studies and datasets behind every rule, with their strength.
- The app's terminal tests (the Packs tab, the start-up screen) run with only their throwaway HOME: GitHub's runners
  set `XDG_CONFIG_HOME`, so the app read the runner's config instead and the Packs-tab test failed in CI since
  v0.22.1, while the app itself was fine.

## v0.24.0 -- 2026-12-19

- **Tools are checked, not just found:** `[tools.NAME]` takes `health` (a command that succeeds when the tool works),
  `current` + `latest` (version commands) and `update`. doctor reports a failing health check; the daily run updates a
  tool when `update` needs no root, else tells you once per new version.
- **`[external] skills`**: skills a tool's own CLI keeps (Astryx, Agent Reach) are counted, never called unmanaged.
- **Astryx pack**: projects with `@astryxdesign/core` get the Astryx rule (init its guide, start from templates, read a
  component before using it, theme through tokens, CLI and Core on the same version).

## v0.23.1 -- 2026-12-19

- A `[skills.NAME]` table with only `listing` no longer resets the skill's pack to core.

## v0.23.0 -- 2026-12-19

**Every project, old and new** (ADR 15):

- **Default packs and guideline rules** (`defaults.toml`, `rules/`): web (WCAG 2.2 AA, Core Web Vitals, the ten
  interaction rules), api (Zalando's guidelines condensed, RFC 9457 errors, OWASP API Top 10, reliability), python,
  go, containers, cloud, tests; recognised by dependencies and files. The lowest layer: everything wins over it.
- **Pack rules** are copied into the project's `.claude/rules` (marked, kept out of git, refreshed by sync; a project's
  own rule is never touched). Copies because Claude Code skips a path-scoped rule linked from outside the repo.
- **`[projects] roots`**: the daily run gives every git repo under them its packs, so old repos are covered too.
- **`vishvakarma scout`**: weekly, the well-starred skill and plugin repos on GitHub the stack doesn't have; listed,
  on the trail and in one notification, never installed (`[scout]`: min_stars, fresh_days, seen).
- shilpa: lane M (motion) for Emil Kowalski's animation skills.

## v0.22.1 -- 2026-12-19

- **Vetting looks where it matters**: only the folders a source gives agents are vetted, so a docs script elsewhere
  in a repo no longer holds a clean skill update (impeccable's was held for one).
- **Hooks in a SKILL.md's front matter** (`hooks:`) are flagged; patterns no longer see the diff's `+` marker.

## v0.22.0 -- 2026-12-19

**On its own** (ADR 14): the stack keeps itself right without being asked.

- A Claude Code session that starts in a git repo turns on the packs its dependencies call for (a background
  SessionStart hook; `use --auto --quiet` is silent and instant when there's nothing to add).
- `vishvakarma daily` (the nightly timer now runs it): the snapshot, then `vishvakarma auto`: clean updates taken,
  risky ones held with one notification per upstream commit, never-used skills listed by name only after
  `unused_days` of snapshots (and listed again once used) in `auto.toml`, doctor's problems as a notification;
  then the trail, stack.lock and auto.toml committed and pushed.
- `[auto]` in stack.toml turns any of it off; `vishvakarma auto -n` shows what it would do.

## v0.21.1 -- 2026-12-19

- `vishvakarma log` shows an entry's note and references (a baseline written by hand, for instance).

## v0.21.0 -- 2026-12-19

**The trail** (ADR 13): what vishvakarma changed, and what the setup looked like and cost each day.

- Every action that changes something is a line in `changes.jsonl`: syncs (and why: `off narada`, `pack mobile on`,
  the app's actions), `use`, updates taken, declined or not taken with their vetting, who ran it and the stack's revision.
- `vishvakarma snapshot` writes the day's setup, yesterday's spend (ccusage) and each skill's 7-day use
  (`/skill-doctor`); `--commit` commits it in the stack's repo and `[log] push` pushes. A daily
  `vishvakarma-snapshot.timer` (00:20, catches up after a missed day) does it for you.
- `vishvakarma log` and `vishvakarma stats` read it back.

## v0.20.0 -- 2026-12-19

Made from measurements (`claude -p /skill-doctor`, `ccusage`) and Claude Code's documented settings (ADR 12):

- **Listing**: `[skills.NAME] listing = "name-only" | "user-invocable-only" | "off" | "on"` writes Claude Code's
  `skillOverrides` (a skill of yours, a source's, or one synced from claude.ai). The listing has a budget (1% of the
  context window) and drops the least-used skills' descriptions past it: on this machine vega, vidhi and visualize
  had lost theirs; skills called by name now list by name only, and the doors keep their descriptions.
- **Rules**: `[rules.NAME] file = ...` links a Markdown rule into each Claude Code profile's `rules/`; its `paths:`
  frontmatter loads it only when matching files are touched.
- **Hooks**: `async = true` (runs in the background) and `if = "Bash(...)"` (spawned only when it matches).
- **The app** gains a **Packs** tab: every pack, where it's on, what it holds; `x` on everywhere, `Space p u` / `Space p r`
  in the project the app was opened in, `Space c u` checks the sources for updates without moving anything. The Skills
  tab shows a per-project skill's pack and its projects, and sources and projects no longer count as agents.
- Doctor's budget leaves out skills listed by name only.

## v0.19.0 -- 2026-12-19

**The stack**: vishvakarma now owns the whole agent setup, declared in files you keep in git (ADRs 9-11).

- **`stack.toml`** declares third-party skill sources (a git repo + folders), Claude Code plugins and their
  marketplaces and options, remote MCP servers (`url`), hooks, `[claude]` settings, the CLIs skills need, and
  description overrides; **`stack.lock`** pins every source to a commit. `sync` clones, checks out the locked
  commit and runs a source's `setup` once per commit.
- **`vishvakarma update`** moves a source forward only after showing what it brings in: files touched, and every
  added hook, MCP server, install script, shell pipe, binary, network call, `eval` or secret read.
- **Packs**: every skill, plugin and server belongs to one; `core` and `always` packs are everywhere, the rest come
  on per project with `vishvakarma use` (detected from the project's dependencies), kept out of git by
  `.git/info/exclude`. `vishvakarma packs`, `vishvakarma pack NAME on|off`.
- **One writer for `~/.claude/settings.json`**: declared plugins, marketplaces, plugin options, hooks and settings
  keys, under ADR 4's rule (an identical hook is adopted, your own different value wins).
- **Fragments**: other tools declare their part in `~/.local/share/vishvakarma.d/*.toml`.
- **Doctor** checks pins, missing tools, plugins outside the stack, folders nobody manages, and the always-on
  description budget.
- Profiles sharing `~/.claude`'s folders are written once, and writes go through symlinks instead of replacing them.
- **New skills**: `shilpa` (design: lanes, plugins, gates, the house rules in full), `vega` (31 speed practices,
  measure first, with a code scanner), `vidhi` (six legal risks before launch, with a scanner and sources) and
  `kirti` (handing wins to Kīrti).
- **shilpa's ten interaction rules**, checked at gate 4 on every screen: the main button in the same spot, labels
  above inputs, errors that explain the fix, scroll position kept, progress shown, unmistakable selected states,
  destructive actions apart, empty states that teach, disabled buttons that say why, readable line length.
- **agni-pariksha** is the door for every review: each lens hands its agent the specialist tools, and a smaller
  review is routed to the one right tool.

## v0.18.1 -- 2026-12-15

Fixes the gate refusing honest text (found re-queueing 37 stories):

- **maryada**: numbers inside code (fenced blocks and `inline`) and numbered-list markers ("2. ") aren't claims;
  a commit hash (030e9f1) isn't a number; "comment KEYWORD" bait matches only an all-caps keyword, so
  "comment out the line" passes.
- **tattvabodha**: "once", "twice" and "thrice" count as the numbers a claim says.

## v0.18.0 -- 2026-12-15

Hardening from two independent reviews:

- **akarshan**:
  - Every rendered field is checked: the mark, a receipt's total and stamp, split tags, an artefact's note and labels.
  - The numbers that shape a chart must be the facts' own or what they prove: bar values (as text too), a count's n and how many are lit, an artefact's positions.
  - A malformed cover is an error, never a crash.
- **tattvabodha**:
  - A count's value must be in its fact's claim (an invented "50,000 users" no longer passes).
  - Malformed claims, ids and shapes are errors, never crashes.
- **maryada**:
  - A ratio in words ("ten times faster") is checked; "three times to be sure" isn't a ratio.
  - A proven share may lead even when it equals a measured figure ("~50% less time" for 100 → 50 ms).
- **anvikshiki**: the draw's odds always sum to 1 within their bounds (any number of options); an option the fit hasn't seen gets the average, never a bonus.
- **mitralabha**: net.py takes today's caps (`NET_TODAY_CAP_LINKEDIN`, `NET_TODAY_CAP_X`) from the caller, so sahaja's quiet day is enforced in code; hellos still go.

## v0.17.1 -- 2026-12-15

- **tattvabodha**:
  - A fact's numbers in words count ("three changes" allows 3).
  - Measurements are results only (time, cost, speed, errors, reach, output size), not settings or specs that changed (an instance from 8 GB to 4 GB): those are plain facts, free to say anywhere.

## v0.17.0 -- 2026-12-15

- **network is now mitralabha** (mitralābha, "the winning of friends", the first book of the Hitopadeśa).
  - **Pacing (sahaja):** the day's number varies inside the limits, a quiet day means no run, each page is read before acting, and the gaps between actions follow human rhythms.
  - **Notes (vagmita's evidence):** ≤ 300 characters, one rare specific shared thing, no pitch or link, at most one direct question, moderately weak ties first. Each note goes through maryada's guard before it's sent.
  - **Unchanged:** its config is still `network.toml` and its ledger the same.
- **post-about-tool is now prakashana** (prakāśana, "publishing"): one publishing recipe for every agent, using sukti for the text, akarshan for the titles and 4:5 pictures, maryada's guard, and sahaja's posting times.

## v0.16.0 -- 2026-12-15

- **anvikshiki** (ānvīkṣikī, "the science of inquiry"): a writing system that improves itself honestly, slowly enough not to learn noise.
  - **The draw:** each story's frame, heat, cover visual, opening and question are drawn at random among the honest options, with the odds logged. Draws are uniform for the first 60 posts per platform, then every option stays between 10% and 60%.
  - **The weekly fit:** log-scale reach against the platform's 14-day median, shrunk toward the average, with old posts fading.
  - **When the odds move:** only when an option is at least 80% likely best and used at least 15 times.
  - **The research loop:** monthly; findings are graded and enter as hypotheses, never as rules.
  - **Who may change what:** loops never edit maryādā or a test.
  - **scripts/learn.py:** `eligible`, `draw`, `fit`.

## v0.15.0 -- 2026-12-15

Five new skills, so a story about real work is written in stages, each by the skill that knows that craft, checked against one set of facts and one set of rules:

- **maryada** (maryādā, "the boundary"): the rules no skill, optimiser or agent may change.
  - **The rules:** truth (every number from the facts); the share up front with the exact figures in the middle; time cuts said right; privacy; the never-list of manipulative tactics (invented numbers, fake scarcity, fake proof, engagement bait, gated giveaways, humblebrags, borrowed authority, flattery, clickbait, outrage).
  - **scripts/guard.py** checks any text against a story's facts; learning loops may never edit it.
- **vagmita** (vāgmitā, "eloquence"): the evidence on persuasion and sales tactics for an engineer's content and networking, graded.
  - **What it covers:** stories plus exact numbers, closing the curiosity gap early, plain results not humblebrags, ungated reciprocity, one answerable question, a rare shared interest, asking directly, short notes, moderately weak ties, sounding like a person and not a template.
  - **The register:** every source in references/evidence.md.
- **sahaja** (sahaja, "natural, unforced"): automated activity that looks and feels like the person. Post times vary daily inside the good window; networking volume varies (normal, lighter, quiet days, lighter weekends); gaps between actions are bursty like human activity. scripts/pace.py plans them, seeded by date.
- **kathashilpa** (kathāśilpa, "the craft of the story"): the blog post in the author's voice. It opens inside the problem with the result's share, tells the hunt with an honest dead end, reveals the exact figures in the middle with how they were measured, and gives the reusable thing away. scripts/blog.py checks it.
- **sukti** (sūkti, "the well-said line"): the LinkedIn and X posts, each for its platform. The hook goes before the fold, results are stated plainly, there's at most one real question, the link is included, and it never uses the same template twice. scripts/posts.py checks them, including variety against recent posts.

## v0.14.0 -- 2026-12-15

- **tattvabodha** (tattvabodha, "knowing what is true"), a new skill: a story's facts before anyone writes a word of it.
  - **What it records:**
    - every claim with its source
    - every measured before → after as structured numbers (with its unit, which way is better and how it was measured)
    - the counts worth telling, the hook assets
    - the story's strength (rated before writing, so the learning loop can tell a strong story from a strong headline)
    - guesses and private names
  - **scripts/facts.py:** `check` (sources, schema, each measurement's numbers in its fact) · `shares` (what the measurements prove, read modestly and said the right way: "~80% less time", "4.9x faster", never "80% faster") · `allowed` (every number later stages may print).

## v0.13.1 -- 2026-12-15

- **akarshan:**
  - Only a before → after's own figures count as "exact figures up front": a version (demo 0.2) or a count (236 databases) is fine.
  - `CHROMIUM` may be a command with arguments.
  - A cover can show the tool's logo (`"logo"`), embedded as an image, never inlined.
  - `% slower` for a time change is refused like `% faster`.

## v0.13.0 -- 2026-12-15

- **akarshan** (ākarṣaṇa, "attraction"), a new skill: titles, hook lines and covers that make a developer stop scrolling, for every place one story goes, each tuned to its platform.
  - **Titles:** the blog title, search title and description, the link preview's title, LinkedIn's first 140 characters and X's first line.
  - **Covers:** 4:5 for LinkedIn and X, 16:9 for the blog, 1200 × 630 for link previews.
  - **Built on the research** in references/: frames per kind of story; percentages up front and exact figures in the middle of the story, said the right way ("% less time", never "% faster"); statements over questions; real before → after over words on a card; type readable at phone size; heat 0–3; colour as mood; a fixed look whose layout varies.
  - **scripts/hooks.py:**
    - `derive` lists the shares and ratios the facts prove, read modestly.
    - `check` checks a spec: lengths, numbers against the facts, wording, heat and word counts.
    - `render` draws each platform's cover through headless Chromium; `html` gives a cover's page.

## v0.12.1 -- 2026-12-15

- **sutradhar**: agents use as few tabs as the task needs, finish what they start in one, and close each when done; the skill says sutradhar now closes a session's tabs when it ends or sits an hour idle (a lent tab is handed back), and no longer parks the last tab on an idle page.

## v0.12.0 -- 2026-12-10

- **network**: every run first says hello to who accepted: `net.py match connections.json` marks the ledger's people found among your newest connections as accepted, `net.py status` lists them in `to_greet` (within `hellos_per_day`, default 10), and after each short, personal LinkedIn message `net.py hello --profile … --message …` logs it once (it refuses links, job/referral/resume asks, placeholders and a second hello). The report lists the hellos.

## v0.11.3 -- 2026-12-10

- **vayu-tools** and **post-about-tool**: Kīrti posts go out on their own (the user holds a veto, never approves); a change the user asks for goes through `kirti revise` (Kīrti 0.9.0).

## v0.11.2 -- 2026-12-10

- **vayu-tools** and **post-about-tool**: a story from the user's work goes to Kīrti as a brief (`kirti idea "…" --file report.html --image clean.png`), which writes the blog post first and then the LinkedIn and X posts that link it; achievements go to `kirti win` (Kīrti 0.8.0 notes each story's wins itself).

## v0.11.1 -- 2026-12-08

- network: about 100 new people a week on each site, 15 a day: `linkedin_per_week` 100 (was 80), `linkedin_per_day` 15 (was 20), `x_per_day` 15 (was 25) and a new `x_per_week` (100), counted like LinkedIn's week.

- **tool-identity** says how a tool's website is published now: every `<tool>.theyashsawarkar.dev` site is served from AWS (S3 + CloudFront) by `.github/workflows/site-aws.yml` on each push to main, signing in through GitHub OIDC (no keys); a new tool copies that workflow, sets the repo's three Actions variables and adds its Cloudflare CNAME. This repo's own site moved the same way.

## v0.11.0 -- 2026-12-03

- **agni-pariksha**, a new skill: puts any application (CLI, TUI, desktop, web, mobile, API, library, extension) through a trial by fire. A panel of perfectionist reviewer agents (UI/UX, code, robustness, and security, performance, accessibility or docs where they apply) reviews it in parallel, the orchestrator verifies and fixes every finding, then a perfectionist tester agent uses and breaks the whole thing; reviewers, fixes and tester loop until all of them say GREEN on the same commit. `scripts/ledger.py` keeps the loop's rounds, findings (stable ids, ones that come back after a fix), decisions and the gate, outside the repo.
- `vishvakarma off NAME` turns a tool and its own skill off together (since v0.10.0 gave narada, sangam and the others a skill of the same name, `off narada` turned off only the skill and left the tool on).

## v0.10.0 -- 2026-12-03

A skill for every Vayu tool (vayu-tools, ekatva, dvarapala, narada, sangam, darshan, sarathi), and Sārathi's MCP server for every agent.

- **A skill for every Vayu tool**, so no agent mixes them up: `vayu-tools` (which tool for which job, and the ones that look alike: phone SMS vs WhatsApp, ask_user vs Sārathi's chat, darshan vs xdg-open), and `ekatva`, `dvarapala`, `narada`, `sangam`, `darshan`, `sarathi`, each saying which call does what, what waits for the user's approval and how to read its result, and what never to do. The MCP servers' descriptions name their skill and say the traps (ekatva's phone paths start at `~`; sangam never through `gh` directly; narada isn't phone SMS).
- **Sārathi's MCP server for every agent**: added to `mcp.toml` (`sarathi mcp --agent {agent}`), not only Claude Code.
- Website: pranali joins the family list in the footer; the site builder passes ruff.
- narada's MCP entry says it has WhatsApp too.
- The website has its skill pages and Skills link again (it had last been built with `build-site.py` alone, which drops them), and `scripts/build-site.py` passes ruff (CI failed since 2026-11-25); the pages it writes are otherwise byte-for-byte the same.
- The website, closer to Vayu's own: the tool's screenshot blurred behind the page, a centred hero with the logo and the verse, the page you're on as the white pill, glass "On this page" and footer panels, releases as cards. No glow behind the logo, no coloured line beside the verse.
- tool-identity: every screen and website follows **the Spatial look** (Vayu's design since 2026-11-25): graphite glass with a lit top edge, very round, near-white where you are, no glows, no all-caps labels.
- The website has Vayu's Spatial look: graphite glass, a floating navigation bar, near-white for links and the main button, and the tool's own colour only as its signature (the logo's glow, the shloka's line, the release dots). No more all-caps labels.

## v0.9.3 -- 2026-11-23

- The `sutradhar` skill covers site recipes (`site_notes`), network rules for testing, replays, and Pause (calls wait while the user has control). `post-about-tool` follows each site's recipe first. (The v0.9.2 tag carries part of this with the version still reading 0.9.1; use 0.9.3.)

## v0.9.1 -- 2026-11-23

- The `sutradhar` skill: work in the background sutra group (bring a tab forward only when the user asks to watch); the last tab is parked on sutradhar's idle page and reused.

## v0.9.0 -- 2026-11-23

- `post-about-tool` publishes through **sutradhar**, in the user's own browser where they're signed in to LinkedIn and X, instead of vaikhari: composing, attaching images (no file picker opens) and posting on each site, scheduling with each site's own scheduler, and `scripts/check.py` for X's weighted length, the thread split and LinkedIn's "see more" fold.
- vaikhari's MCP server is gone from the store (vaikhari is retired; sutradhar does its job).
- The `sutradhar` skill: approvals are off by default (only payments, passwords, OTPs and CAPTCHAs wait for the user); upload through a page's "add photo" button.

## v0.8.0 -- 2026-11-23

- New skill `sutradhar`: how agents use the user's real browser through sutradhar: the snapshot → act loop with refs, frames and shadow DOM, forms, files, dialogs, waits, the steps that are always the user's (payments, passwords, OTPs, CAPTCHAs) and what to do when one is handed to them, approvals, Stop, real mouse and keyboard, and `sutradhar call` for agents without MCP.

## v0.7.0 -- 2026-11-23

- Every agent gets **sutradhar**'s MCP server (`sutradhar mcp --name <agent>`): the user's real browser (Chrome, Firefox, Zen), with payments, passwords and OTPs handed to the user.

## v0.6.0 -- 2026-11-17

- `job-hunt` searches eight more boards besides LinkedIn: **Indeed** and **Naukri**, plus **Hirist** (tech-only), **Cutshort** and **Wellfound** (startups), **Internshala** (fresher and 0-2 year jobs), **foundit** (ex-Monster India) and **Instahyre** (curated, matched to the profile). They are listed as `sites` in `job-hunt.toml`, all nine by default.
  - Every board is used signed in. Each run checks the sign-ins first and asks the user to sign in where needed; it never types a password or code. A board's own picks for the signed-in profile (Instahyre's Opportunities, Naukri's recommended jobs, LinkedIn's top picks) are read only where that account is the candidate's (`candidate_accounts`).
  - Scoring now leans toward getting hired quickly: fresh postings with few applicants, a named recruiter, and boards whose recruiters reply. `scripts/boards.js` reads their result lists and job pages (each card comes with its job's own link) and spots captcha or access-denied pages.
  - Reports and chat messages group the job links by the site they came from: a heading per site, numbered straight down the message. `jobs.py message` records the numbers it showed (`shown` in the report's .json), so "she applied to 2 and 5" finds the right jobs.
  - Each board's job id is kept (`indeed:<jk>`, `naukri:<number>`, …; LinkedIn's stays a bare number, so old ledgers still match). The same job found on two boards is shown once, matched by company and title.
- New skill `network`: grows the user's network on LinkedIn and X in their own browser. It finds startup founders and CTOs, tech recruiters, engineers at target companies and developers in their stack (hiring posts first), scores each one and sends LinkedIn connection requests. It saves a short, specific note for the best few, because Free accounts get only a handful each month. On X it follows people and lists posts worth a reply; it never DMs, replies or likes.
  - **The ledger** (`contacted.csv`, kept by `scripts/net.py`): every person ever requested, followed, skipped or found already connected, under one key per person (`linkedin:<slug>`, `x:<handle>`) whatever URL form the page gives. The skill runs `net.py check` before each click and `net.py log` right after it, so no one is contacted twice. Only a failed click can be retried.
  - Safe limits per run, day and week (LinkedIn) and per day (X), notes per month, and a note-length check. It stops at once on any limit, captcha or security page (`__nwLimit()` in `scripts/social.js`), and writes a report per run.
- New skill `job-hunt`: browses LinkedIn in the user's own browser, at a person's pace, for jobs that fit their resume, scores each one (why it fits, what's missing) and finds the recruiters and hiring team. It keeps the resume, a profile drawn from it, the jobs already applied to and those already shown in a data folder (`~/Documents/job-hunt` by default), so no job comes up twice. `scripts/jobs.py` keeps the lists and writes each run's report. It only reads: it never applies, connects or messages unless asked, and never guesses an email.
  - It works with LinkedIn's 2026 job search: the filters go in the search words, and each card is opened to get its job id. `scripts/linkedin.js` reads the result list, a job (header, hiring team, requirements) and a people search.
  - It fetches the resume from WhatsApp or mail through narada, once.
  - `jobs.py message` turns a report into a chat message (one block per job: place, why, gaps, link, contacts), and the skill sends or schedules it through narada.

## v0.5.0 -- 2026-11-09

- **Vim keys in the app, with `Space` as the leader**, the grammar every Vayu tool shares ([ADR 8](docs/adr/0008-the-space-grammar.md)). It opens in NORMAL mode; the filter and a new skill's name are INSERT. Counts (`4j`, `5G`), `gg`, `Ctrl+d`/`Ctrl+u`, `H`/`L` for the tabs (`Tab`, `h`/`l` and `1`-`3` still work), `/` with `n`/`N`, `yy` copies the path, `dd` takes back from an agent.
- After `Space` a which-key strip shows what can follow (after 0.3 s); `Space Space` is a palette of every action; `?` lists the keys of the tab you're on, generated from the same table.
- `x` (off / on for every agent) now asks first, and every question takes only `y` as yes: a stray `Enter` changes nothing.
- Moved, and they say so for one release: a new skill is `Space a s` (`n` is the next match now), settings `Space e c` (was `c`), take back `dd` (was `u`), sync `Space r s` (was `s`), doctor `Space c d` (was `d`), test `Space c t` (was `t`).
- The keys are data (`BINDS` in `vishvakarma/tui.py`), resolved by Vyom's keys module, vendored as `vishvakarma/keys.py` (standard library only); `scripts/keybinds.py` writes the `# keybind:` lines and CI checks them and the README table.

## v0.4.2 -- 2026-11-06

- `dsr`: never a one-liner. Every work row is at least 5 sentences (what, why, how, what was checked, the outcome), all from work that really happened; `dsr_render.py` refuses a shorter row (`min_sentences` in dsr.toml; the lunch row is exempt).

## v0.4.1 -- 2026-11-05

- `tool-identity`: every corner is rounded, in every tool (`╭╮╰╯`, never `┌┐└┘` or `┏┓┗┛`), and so are the website's callouts.

## v0.4.0 -- 2026-11-03

- A logo and a shloka at the top of the README and the website: every Vayu tool has them now.
- New skills: `tool-identity` (every tool's name, logo and shloka) and `post-about-tool` (posts carry an image; terminal tools are shot in their own big terminal, on demo data).

## v0.3.1 -- 2026-11-02

- **dsr: one fixed structure, a thread per week, links to the commits.**
  The skill no longer studies past DSRs for their format: it's written
  down (greeting, date, the Time | Tasks table, the day's commits grouped
  by project, sign-off) and `dsr_render.py` produces it. Weeks run Monday
  to Saturday: Monday's DSR is a new mail with the week's subject
  (`subject_template`), Tuesday to Saturday reply to everyone in that
  thread; Sunday is refused. Recipients are `to` and `cc` in dsr.toml (a
  name alone is looked up once, then saved with its address).
- `dsr_commits.py` gives each commit its GitHub or GitLab link and whether
  it's pushed; `dsr_render.py --commits` puts the pushed, non-merge ones
  at the bottom and refuses unpushed ones (their links wouldn't open)
  unless `--skip-unpushed`. It also writes `send.json`: new or reply, the
  subject, the search for the week's thread, to and cc.

## v0.3.0 -- 2026-11-02

- **Renamed from kaushal to vishvakarma** (विश्वकर्मा, the divine craftsman). The
  command is `vishvakarma`, the repository
  github.com/Theyashsawarkar/vishvakarma (the old address redirects), the
  service `vishvakarma.service`. The first run moves your skills and settings
  (`~/.config/kaushal`) to `~/.config/vishvakarma`; Vayu's MCP servers it hands
  to agents carry their new names too (narada, vaikhari, dvarapala).

## v0.2.2 -- 2026-11-02

- Fixed the tests after darshan joined (v0.2.1 failed CI, nothing else changed).

## v0.2.1 -- 2026-11-02

- darshan joins the MCP servers: agents can show you a file and hear what you ask about it.

## v0.2.0 -- 2026-10-28

- **The app, `kaushal ui`**: every skill, tool and agent in three tabs, in
  the look of Vayu's other terminal tools. Read, edit (Vayu's: your own
  copy) and create skills, edit their settings; test a tool (start it, do
  the MCP handshake, list its tools); see what every agent has and what a
  sync would change; sync, doctor, turn things off, take back one agent's,
  all without leaving it. Follows varna's theme.
- **`kaushal off NAME` / `kaushal on NAME`**: turn a skill or tool off for
  every agent and back (`~/.config/kaushal/off.toml`).
- A launcher entry ("kaushal"), installed by install.sh.
- **A Skills page** on the website: every skill as a card, and a page for
  each with its full instructions and files, linked from every page's top
  bar. The README's skills list is now written from skills/, so it never
  misses one (`scripts/site.py`, around the shared site generator).

- **prasar** joins the MCP servers: agents can check, draft and propose
  posts for X and LinkedIn; every post waits for the user's approval.

- **A website**: theyashsawarkar.github.io/kaushal, built from the README,
  this changelog and seven decision records (docs/adr/) by the generator
  every Vayu tool shares; a how-it-works diagram; the README explains how
  kaushal works in Vayu.

## v0.1.0 -- 2026-10-28

- **Skills for every agent.** Skills are folders with a SKILL.md (the open
  Agent Skills format): Vayu's ship in `skills/`, yours go in
  `~/.config/kaushal/skills/` (`kaushal new NAME`). `kaushal sync` links
  them into Claude Code (every vesha profile shares them), Codex and the
  shared `~/.agents/skills`, which opencode and other agents read; agents
  that don't read skill folders get an index in their instructions file.
- **Tools for every agent.** `mcp.toml` lists Vayu's MCP servers (anumati,
  ekatva, sandesh, sangam); sync registers the installed ones with Claude
  Code (every profile, vesha's included), Codex, Gemini CLI and opencode.
  `{agent}` in args or env becomes the agent's name. Yours go in
  `~/.config/kaushal/mcp.toml`; `enabled = false` leaves one out.
- **Never touches what isn't its own**: what it added is recorded, a
  skill or server removed from kaushal is removed from the agents, a
  folder or server of yours with the same name is left alone, and
  `kaushal unsync` takes everything back. `kaushal doctor` checks it all.
- **Synced at login** (`kaushal.service`) and on install, so a new agent
  or account gets everything without asking.
- **The `dsr` skill**: the Daily Status Report, from the day's commits to
  an HTML table sent as a reply-all in the DSR thread, with scripts that
  collect the commits (`dsr_commits.py`) and check and render the
  timetable (`dsr_render.py`).
