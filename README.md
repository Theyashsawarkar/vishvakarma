<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg">
    <img alt="vishvakarma" src="assets/banner-dark.svg" width="560">
  </picture>
</p>

<!-- identity -->
<p align="center">
  <b>विश्वतश्चक्षुरुत विश्वतोमुखो विश्वतोबाहुरुत विश्वतस्पात् ।<br>
  सं बाहुभ्यां धमति सं पतत्रैर्द्यावाभूमी जनयन्देव एकः ॥</b><br>
  <i>Eyes, faces, arms and feet on every side: the one maker forges heaven and earth with his hands.</i><br>
  <sub>Ṛgveda 10.81.3</sub>
</p>
<!-- /identity -->

<p align="center">
  <b>Every skill and tool, in every AI agent.</b><br>
  Claude Code on every account, Codex, opencode, Gemini CLI: whichever agent you open, it already has your skills and your tools.
</p>

<p align="center">
  <a href="https://github.com/Theyashsawarkar/vishvakarma/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Theyashsawarkar/vishvakarma/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/Theyashsawarkar/vishvakarma/releases"><img alt="Release" src="https://img.shields.io/github/v/release/Theyashsawarkar/vishvakarma?color=f9e2af&label=release"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-f5e0dc"></a>
  <img alt="Python 3.11+, no dependencies" src="https://img.shields.io/badge/python-3.11%2B%2C%20stdlib%20only-a6e3a1">
</p>

> *Vishvakarma* (विश्वकर्मा) is the divine craftsman of Hindu tradition: what you
> teach once, every agent knows.

You use more than one AI agent: Claude Code (maybe on several accounts),
Codex, opencode, Gemini CLI. Each keeps its own skills, its own MCP servers
and its own global instructions, in its own format and folder. Teach one
agent a job and the others don't know it; add a tool to one and the others
can't use it; log in to a second Claude account and it has none of them.

**vishvakarma** keeps your skills and tools in one place and puts them into
every agent it finds, so whichever agent you open, in whichever account,
has all of them:

- **Skills** are folders with a `SKILL.md`, the open
  [Agent Skills](https://agentskills.io) format: a description saying when
  to use it, step-by-step instructions, and helper scripts.
- **Tools** are MCP servers, listed once in `mcp.toml`.
- **`vishvakarma sync`** links the skills and registers the tools in each
  agent's own config, and runs at every login, so a newly installed agent
  or a new account gets everything without you doing anything.

It's part of [Vayu](https://github.com/Theyashsawarkar/vayu), and ships
Vayu's skills and tools, but works on its own: standard library Python, no
dependencies.

## How it works

<p align="center">
  <img alt="vishvakarma sync gives the skills and MCP servers in one store to every agent" src="assets/how-it-works.svg" width="880">
</p>

1. **One store.** Skills and MCP servers are kept in one place: Vayu's in
   this repository, yours in `~/.config/vishvakarma/`.
2. **Written into each agent's own config.** `vishvakarma sync` puts them
   where each agent already looks, in its own format: skills are linked
   (so editing one takes effect everywhere at once), servers registered,
   and agents that don't read skill folders get a short index of the
   skills in their instructions file. Nothing runs between an agent and
   its tools: each loads them the way it always does, however it's
   started ([ADR 2](docs/adr/0002-one-store-synced-into-each-agent.md)).
3. **Only its own.** It records what it added and never changes anything
   else ([ADR 4](docs/adr/0004-change-only-what-kaushal-added.md)).
4. **Always current.** It syncs at every login and whenever vishvakarma is
   installed or updated, so a new agent, account or tool is covered without
   asking
   ([ADR 5](docs/adr/0005-sync-at-login-and-on-install.md)).

Why it's built this way: the [decision records](docs/adr/0001-record-architecture-decisions.md).

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/Theyashsawarkar/vishvakarma/main/install.sh | bash
systemctl --user enable vishvakarma     # sync at every login
```

On Vayu, `kosha install vishvakarma` does both (Vayu starts the unit at login).
It needs Python 3.11 or newer and git.

## The app

<p align="center">
  <img alt="vishvakarma ui: every skill, which agents have it, its files and settings" src="assets/screenshots/skills.png" width="900">
</p>

`vishvakarma ui` shows every skill, tool and agent in one place, in three tabs:

- **Skills**: Vayu's and yours, which agents have each, its files and
  settings. Read one, edit it (editing one of Vayu's makes your own copy,
  which replaces it), edit its settings, start a new one, turn one off.
- **Tools**: the MCP servers, whether each is installed and in which
  agents. Test one: vishvakarma starts it, does the MCP handshake and lists
  its tools, so you know it works before an agent needs it.
- **Agents**: every agent and Claude Code account it found (and the ones
  not installed), whether each is up to date, what vishvakarma added to it,
  and what a sync would change. Take back vishvakarma's things from one agent.

The top bar says whether every agent is in sync; `Space r s` syncs, `Space c d`
runs the doctor, both without leaving the app. On Vayu it's a tmux popup on
`prefix A`, and in the app launcher.

<p align="center">
  <img alt="The Tools tab: every MCP server, in which agents" src="assets/screenshots/tools.png" width="440">
  <img alt="The Agents tab: every agent, up to date or not" src="assets/screenshots/agents.png" width="440">
</p>

### Keys

Vim keys, with `Space` as the leader, the same grammar as every Vayu tool:
the app opens in NORMAL mode (keys are commands, typing changes nothing);
the filter and a new skill's name are INSERT (`Esc` goes back). After
`Space`, a strip shows what can follow; `Space Space` finds any action by
name; `?` lists every key of the tab you're on. Anything that changes every
agent asks first, and only `y` says yes.

| Key | Does |
| --- | --- |
| `j` / `k` | Move down / up (counts work: `4j`) |
| `gg` / `G` | First / last item (`5G`: the fifth) |
| `Ctrl+d` / `Ctrl+u` | Half a page down / up |
| `H` / `L` | Previous / next tab (`Tab`, `h` `l` and `1` `2` `3` work too, so a count starts at 4; Packs: `Space t p`) |
| `Enter` | Read the skill / test the tool / open the agent's folder / list everything in the pack |
| `e` | Edit the skill (one of Vayu's: your own copy first) |
| `x` | Turn the skill or tool off for every agent, or back on; on Packs, the pack on or off in every session (asks) |
| `dd` | Take back what vishvakarma added to the agent (asks) |
| `yy` | Copy the path (a tool: its command; a pack: its name) |
| `/` | Filter the list (`n` / `N`: next / previous match; `Esc` clears) |
| `n` / `N` | Next / previous match |
| `r` | Reload |
| `?` | Every key |
| `q` / `Esc` | Quit (`Esc` clears a filter first) |

| Leader | Does |
| --- | --- |
| `Space Space` | The palette: every action, by name |
| `Space ?` / `Space q` | Every key / quit |
| `Space t s` / `Space t t` / `Space t a` / `Space t p` | The Skills / Tools / Agents / Packs tab |
| `Space f f` | Filter the list |
| `Space a s` | A new skill of your own, opened in your editor |
| `Space e e` / `Space e c` | Edit the skill / its settings (`~/.config/vishvakarma/NAME.toml`, from its example) |
| `Space d d` | Take back what vishvakarma added to the agent (asks) |
| `Space r r` / `Space r s` | Reload / sync every agent |
| `Space c d` / `Space c t` / `Space c u` | Check: the doctor / test the tool / the sources for updates (shows what each would bring in; moves nothing) |
| `Space p u` / `Space p r` | Use the pack in the project the app was opened in / remove it from there (asks) |
| `Space p x` | Turn the pack on or off in every session (asks) |
| `Space m x` | Turn the skill or tool off or on (asks) |
| `Space y y` | Copy the path |
| `Space o e` / `Space o f` | Open SKILL.md in your editor / open the folder |

Typing (INSERT): `Enter` confirms, `Esc` cancels, `Ctrl+j` / `Ctrl+k` move
the list while filtering, `Ctrl+u` clears.

Keys that moved say where they went, for one release: `n` (a new skill: now
`Space a s`; `n` is the next match), `c` (settings: `Space e c`), `u` (take
back: `dd`), `s` (sync: `Space r s`), `d` (doctor: `Space c d`), `t` (test:
`Space c t`).

## Use

| Command | What it does |
|---|---|
| `vishvakarma` | lists the skills, MCP servers and agents it found |
| `vishvakarma ui` | the app ([above](#the-app)) |
| `vishvakarma sync` | gives every agent all of it (`-n`: only say what would change) |
| `vishvakarma doctor` | checks every agent has everything; exit 1 if not |
| `vishvakarma off NAME` | turns a skill or tool (a tool and its own skill together) off for every agent (`vishvakarma on NAME` turns it back on); kept in `~/.config/vishvakarma/off.toml` |
| `vishvakarma unsync` | takes back everything vishvakarma added |
| `vishvakarma new NAME` | starts a skill of your own in `~/.config/vishvakarma/skills/NAME` |
| `vishvakarma path [NAME]` | where the skills (or one skill) live |

## Where each agent gets them

An agent counts when its command is on your PATH or its folder exists.

| Agent | Skills | MCP servers | Instructions |
|---|---|---|---|
| Claude Code | linked into `~/.claude/skills` (reads them itself) | `~/.claude.json`, and every [vesha](https://github.com/Theyashsawarkar/vesha) account's profile | (none needed) |
| Codex | linked into `~/.codex/skills` | a marked block in `~/.codex/config.toml` | index in `~/.codex/AGENTS.md` |
| opencode | reads `~/.agents/skills` itself | `~/.config/opencode/opencode.json` | tools in its `AGENTS.md` |
| Gemini CLI | index in `~/.gemini/GEMINI.md` | `~/.gemini/settings.json` | index in `GEMINI.md` |
| any agent | linked into `~/.agents/skills`, the convention's shared folder | | |

The **index** is a short block listing the tools and each skill's
description with the path of its SKILL.md; agents that don't read skill
folders themselves read it, and open a skill's file when a task matches.

**It never touches what isn't its own.** vishvakarma records what it added
(`~/.local/state/vishvakarma/state.json`) and changes only that and its marked
blocks; your other settings, servers and lines stay as they are, files are
written atomically and keep their permissions, and a TOML file is checked
before it's written. A skill folder or server of yours with the same name
wins (sync says so). Remove a skill or server from vishvakarma and the next
sync removes it from the agents; `vishvakarma unsync` takes everything back.

## Your own skills and tools

```sh
vishvakarma new standup          # ~/.config/vishvakarma/skills/standup/SKILL.md
$EDITOR ~/.config/vishvakarma/skills/standup/SKILL.md
vishvakarma sync
```

A skill's `description` is what agents choose it by: say what it does
**and when to use it**. Your skills stay on your machine; a skill of yours
with the same name as one of Vayu's replaces it.

Tools go in `~/.config/vishvakarma/mcp.toml`, in the same form as
[mcp.toml](mcp.toml):

```toml
[servers.mytool]
description = "What it gives agents"
command = "mytool"
args = ["mcp"]
env = { MYTOOL_AGENT = "{agent}" }   # {agent}: claude, codex, gemini, opencode

[servers.sangam]
enabled = false                      # leave one of Vayu's out
```

Only servers whose command is installed are registered.

## The stack: everything else, declared and pinned

Third-party skills, Claude Code plugins, remote MCP servers, hooks, settings
and the tools they need go in `~/.config/vishvakarma/stack.toml`; keep that
folder in a git repo of your own (it's private: it may name your projects).
`vishvakarma sync` makes the agents match it; `stack.lock` beside it pins
every source to a commit.

```toml
[packs.mobile]                         # core is always on; "always" packs too; the rest per project
description = "Expo and React Native apps"
detect = { deps = ["expo", "react-native"] }

[sources.callstack]                    # skills from a git repo, pinned in stack.lock
repo = "callstackincubator/agent-skills"
skills = ["skills/react-native-best-practices"]
pack = "mobile"

[plugins."expo@claude-plugins-official"]   # a Claude Code plugin
pack = "mobile"

[plugins."ponytail@ponytail"]
repo = "DietrichGebert/ponytail"       # its marketplace
options = { ledger = true }

[servers.21st]                         # a remote MCP server
url = "https://21st.dev/api/mcp"

[overrides.some-skill]                 # a calmer description, without forking the skill
description = "Only when the design router names it."

[hooks.check]                          # a Claude Code hook
event = "PostToolUse"
matcher = "Edit|Write"
command = "~/.local/bin/check.sh"
async = false                          # true: runs in the background, never holds up a turn
# if = "Bash(git *)"                   # only spawn it when the tool call matches

[skills.kathashilpa]                   # how a skill is listed (Claude Code's skillOverrides):
listing = "name-only"                  # on, name-only, user-invocable-only or off; frees the listing budget

[rules.ui]                             # a rule linked into ~/.claude/rules (its paths: frontmatter scopes it)
file = "~/.local/share/vishvakarma.d/rules/ui.md"

[claude]                               # settings.json keys kept set
cleanupPeriodDays = 60

[tools.agent-reach]                    # a CLI a skill needs: doctor checks it
check = "agent-reach version"
install = "uv tool install …"

[budget]
description_tokens = 9000              # doctor warns when always-on descriptions cost more
```

| Command | What it does |
| --- | --- |
| `vishvakarma update [NAME]` | fetch upstream, show what the change brings in (hooks, MCP servers, install scripts, shell pipes, binaries, network calls), move the pin only when you accept (`-y` after reading) |
| `vishvakarma packs` | every pack, what's in it, where it's on, and which this project would use |
| `vishvakarma pack NAME on\|off` | a pack in every session, or not |
| `vishvakarma use [PACK...]` | packs in this project only (no names: by its dependencies; `--off PACK`): skills in `.claude/skills`, plugins in `.claude/settings.local.json`, all kept out of git by `.git/info/exclude` |
| `vishvakarma tools [--install]` | the CLIs the stack needs |

Other tools add their part as a **fragment**, `~/.local/share/vishvakarma.d/<tool>.toml`,
in the same form (Vayu's dotfiles declare their Claude Code hooks there); your
stack.toml wins key by key. Why it works this way: ADRs [9](docs/adr/0009-a-declared-stack-with-a-lock.md),
[10](docs/adr/0010-packs-per-project.md), [11](docs/adr/0011-one-writer-and-fragments.md) and
[12](docs/adr/0012-the-listing-budget.md). The app's **Packs** tab (`Space t p`) shows every pack and turns
one on everywhere (`x`) or in the project you opened it in (`Space p u`); `Space c u` checks the sources for updates.

## The trail: what changed, and what it cost

Everything vishvakarma changes is written down, so you can follow it later
(ADR [13](docs/adr/0013-the-trail.md)):

- **`changes.jsonl`**: one JSON line per action that changed something (a sync, an update taken or
  declined with what its vetting found, a pack switched, a project's packs, a skill turned off):
  when, who ran it (a terminal, an AI agent, the login timer), the stack's git revision, and every
  change per agent. A sync that changes nothing writes nothing.
- **`daily/YYYY-MM-DD.json`**: a snapshot of the setup (skills everywhere and per project, the
  always-on cost, pins, packs, projects, doctor's problems), yesterday's spend from
  [ccusage](https://github.com/ryoppippi/ccusage) (cost, tokens by kind, sessions, how much the
  three dearest made) and every skill's 7-day use from Claude Code's `/skill-doctor`, when those
  are installed.

```toml
[log]
dir = "~/.config/vishvakarma/log"   # inside your stack's repo: the history is git's too
push = true                         # vishvakarma snapshot --commit pushes as well
```

| Command | What it does |
| --- | --- |
| `vishvakarma log [-n N] [--json]` | the last changes, newest last |
| `vishvakarma snapshot [--commit] [--no-usage]` | today's snapshot (the `vishvakarma-snapshot.timer` takes one daily and commits it) |
| `vishvakarma stats [--days N]` | the snapshots as a trend: always-on tokens, cost, sessions, cache-read share, most and never used skills |

## On its own

Once set up, nothing here needs you day to day (ADR [14](docs/adr/0014-self-tuning.md)):

| When | What happens |
| --- | --- |
| Every login | `vishvakarma sync`: every agent gets what the stack declares |
| A Claude Code session starts in a git repo | its packs come on if its dependencies call for them (a background hook; the next session has them) |
| Every night (`vishvakarma-snapshot.timer`, 00:20) | `vishvakarma daily`: the snapshot; updates whose vetting is clean are taken, risky ones are held and you get one notification; never-used skills go name-only after 30 days of snapshots (and back when used); doctor's problems become a notification; the trail, stack.lock and auto.toml are committed and pushed |

What it decided on its own is in `auto.toml` (stack.toml always wins over it) and on the trail.
Left to you on purpose: a risky update (`vishvakarma update NAME`), sign-ins, root installs.

```toml
[auto]                       # every key optional; these are the defaults
packs = true                 # packs at session start
updates = "clean"            # "off": all updates by hand
listing = true
unused_days = 30
keep = ["dsr"]               # never named-only (the doors always are kept)
notify = true
```

## Every project, old and new

vishvakarma ships default packs for common stacks (`defaults.toml`: web, api, python, go, containers,
cloud, tests), each with guideline rules (`rules/*.md`: accessibility and Core Web Vitals, API design
and the OWASP API Top 10, secure containers, least-privilege cloud, deterministic tests...). A rule
is copied into a project's `.claude/rules` when its pack is on there, kept out of git, refreshed by
every sync, and loads only when Claude touches the files its `paths:` names. (Copies, not links:
Claude Code doesn't load a path-scoped rule that links outside the repo, and project rules apply
only in a folder you've trusted.)

```toml
[projects]
roots = ["~/personal", "~/codes"]   # every git repo under these gets its packs, daily
depth = 3
ignore = ["*/node_modules/*"]

[scout]                             # weekly: well-starred skill/plugin repos you don't have (never installs)
min_stars = 10000
seen = ["owner/repo"]               # already looked at
```

`vishvakarma scout` lists what it found; adopt one by vetting it and adding it to stack.toml.

## Vayu's skills

<!-- skills: written by scripts/site.py from skills/ -->
28 skills, each with its full instructions on the [Skills page](https://theyashsawarkar.github.io/vishvakarma/skills/):

| Skill | What it does, and when an agent uses it |
|---|---|
| [`agni-pariksha`](skills/agni-pariksha/SKILL.md) | Put an application through a trial by fire - a panel of perfectionist reviewer agents (UI/UX, code, robustness, plus security, performance, accessibility or docs when they apply) review it in parallel, every finding is fixed, then a perfectionist tester agent runs and breaks the whole thing, and the loop repeats (reviewers, fix, tester, fix) until every one of them gives a green signal on the same commit. Works for any kind of application - CLI, TUI, desktop GUI, website, web app, mobile app, API or service, library, browser extension. Use when the user asks to review, audit, harden, polish or test a tool or app "from every angle", "until it's perfect", with several agents, a review loop or a green signal from everyone, or names agni-pariksha; and as the door for any smaller review (a diff, security, a design doc, speed, looks), to pick the one right tool. |
| [`akarshan`](skills/akarshan/SKILL.md) | Write the titles, hook lines and cover images that make a developer stop scrolling, for one story in every place it goes (the blog post's title and search title, its link preview, the LinkedIn post's first lines and image, the X post's first line and image), each tuned to its platform, from the story's real facts and the research on headlines and thumbnails. Use whenever titles, hooks, headlines, thumbnails, covers or OG images are needed for a blog post, a LinkedIn or X post, a launch or a README, or when asked to make a title or cover "more engaging", "catchier", "clickable" or "less technical". Covers story kinds and their frames, percentages instead of exact figures up front, the heat dial (up to playful), per-platform sizes, and scripts/hooks.py to derive the shares the facts prove, check a spec and render every platform's cover. |
| [`anvikshiki`](skills/anvikshiki/SKILL.md) | Make a writing system improve itself honestly - draw each story's frame, heat, cover visual, opening and question at random among the honest options (with the odds logged), learn from real reach slowly with a model that can't fool itself at a few posts a week, and keep the skills current from new published research graded by evidence, proposing changes but never editing the rules or the tests. Use when setting up or running the learning loop for Kīrti or any system that writes posts, when asked whether a frame, title style, cover or posting time "works", when new research on headlines, thumbnails, persuasion or platform algorithms should be checked against the skills, and when a skill is to be changed because of data or research. scripts/learn.py does the draws and the weekly fit. |
| [`darshan`](skills/darshan/SKILL.md) | Show the user a PDF, image or Markdown file in their terminal (a tmux popup) through darshan (tools mcp__darshan__*), find such files anywhere on the system by name, and answer the questions they ask about what they're reading, beside the page. Read this before the first darshan call, and whenever you want the user to look at a document, picture, report or Markdown file you made or found, when they ask to see or read one, or when they ask about the page they're on. Covers opening, finding, the question-and-answer loop, and what not to use it for. |
| [`dsr`](skills/dsr/SKILL.md) | Write and send the user's Daily Status Report (DSR), the end-of-day email with a Time \| Tasks table and links to the day's commits, for any date. Builds the day from the user's git commits, checks the timetable (start and end, lunch, no gaps) and sends it through narada as an HTML table in its weekly thread - a new mail on Monday, a reply-all to the previous DSR Tuesday to Saturday. Use when the user asks for a DSR, daily status report, daily report, status mail or end-of-day update, or to send or backfill one for a date. |
| [`dvarapala`](skills/dvarapala/SKILL.md) | Ask the user, or have them approve, through dvarapala (tools mcp__dvarapala__*) - ask_user for a decision you need (one to four questions with options; it opens on the laptop and the user's phone at once), request_commands for commands that need root or that your sandbox blocks (as root or as the user), and secrets (API tokens, passwords) the user types into its window and that land in a file you read. Read this before the first dvarapala call, whenever you would ask the user a question, need sudo or root, hit a sandbox or permission block, or need a token or password. Covers when to use which, writing good questions and commands, reading the results, and what never to do. |
| [`ekatva`](skills/ekatva/SKILL.md) | Use the user's Android phone from the laptop through ekatva (tools mcp__ekatva__*) - its status, ringing or locking it, reading and sending SMS, placing and ending calls, its clipboard, browsing and reading its files, installing an APK you built and reading its logs, calling Vayu apps linked on the phone or laptop, and keeping the laptop awake (jyoti). Read this before the first ekatva tool call, and whenever the user asks about their phone, an SMS, a call, a file on the phone, putting a build on the phone, or keeping the laptop awake. Covers which tool does what, phone paths (~/Download, never /Download), what waits for the user's approval, installs and their outcomes, and what never to do. |
| [`job-hunt`](skills/job-hunt/SKILL.md) | Search LinkedIn, Indeed, Naukri, Hirist, Cutshort, Wellfound, Internshala, foundit and Instahyre in the user's own browser (signed in to each) to find jobs that fit a candidate's resume, skip the ones already applied to (and say which were shown before), find the recruiters, hiring managers and HR contacts for each job, and send the results as a clean chat message (WhatsApp, Google Chat, mail) through narada, with the job links grouped by the site they came from. Keeps the resume (analysed into a profile), the list of jobs applied to and the jobs already shown in a data folder, and writes a ranked report per run. Use when the user asks to find jobs, look for openings, search LinkedIn, Indeed, Naukri or other job boards, find jobs matching a resume, find recruiters or HR for a job, send job links to someone, mark a job as applied, or set up or update the resume for the job search (including fetching it from WhatsApp or mail). |
| [`kathashilpa`](skills/kathashilpa/SKILL.md) | Write the long form of a story - the blog post - in the author's own voice, from the story's checked facts (tattvabodha's story.json) - start inside the problem, put the result's share in the first lines, tell the hunt and an honest dead end, reveal the exact before -> after figures in the middle with how they were measured, give the reusable code or checklist away, end with the one lesson. Use whenever a blog post, write-up, case study, postmortem, devlog or long-form story about real work is wanted (Kīrti runs it after the facts stage), or to rewrite one in the author's voice. scripts/blog.py checks the result (shape, length, every number against the facts, the reveal in the middle, maryada's rules). |
| [`kirti`](skills/kirti/SKILL.md) | Hand finished work to Kīrti, the tool that turns the user's real achievements into blog posts, LinkedIn and X posts and résumé notes - `kirti idea` for a story (a measurable improvement, a hard bug found, a feature or tool shipped, a migration), `kirti win` for a smaller one-liner, `kirti revise` when the user wants a post or blog post changed, `kirti show/blog/skip`. Use before ending any task that produced something worth telling (without being asked, if the user's instructions say so), and whenever the user asks to change, check, skip or see a post, blog post or story. |
| [`maryada`](skills/maryada/SKILL.md) | The rules no writing skill, optimiser or agent may break or change - truth (every number from the story's facts), the share up front with the exact figures in the middle, privacy, and the never-list of manipulative tactics (invented numbers, fake scarcity, fake proof, engagement bait, humblebrags, borrowed authority, clickbait the post doesn't close). Use whenever text will be published under the user's name (a blog post, a LinkedIn or X post, a title, a cover, a connection note or hello), and as the gate after every writing stage. scripts/guard.py checks any text against a story's facts and the rules; other skills and tools call it, and self-improvement loops may never edit this skill. |
| [`mitralabha`](skills/mitralabha/SKILL.md) | Grow the user's professional network on LinkedIn and X in their own browser (Claude in Chrome) - say a short personal hello to everyone who accepted, find startup founders and CTOs, tech recruiters, engineers and engineering managers, and active developers in the user's stack, send LinkedIn connection requests (with a short, specific note for the best few) and follow people on X, at a person's pace and within safe daily and weekly limits. Keeps a ledger of everyone ever requested, followed or skipped, so no one is contacted twice, and writes a report per run with X posts worth replying to. Use when the user asks to grow or expand their network, find people to connect with, send connection requests, network for jobs, follow people on X, find founders, recruiters or engineers to reach, check who accepted, or see who was already contacted. |
| [`narada`](skills/narada/SKILL.md) | Read, search, draft and send the user's Gmail, Google Chat and WhatsApp through narada (tools mcp__narada__*) - inbox and sections, Gmail search, whole threads, attachments, chat spaces and DMs, WhatsApp chats, statuses, photos, voice notes, polls, replies, forwards, scheduled sends, and a digest of what came today. Read this before the first narada call, and whenever the user asks about their mail, a chat, WhatsApp, a message from someone, sending or replying to anyone, or "what did I get today". Covers picking the right channel, finding the right person, ids, sending safely (why, ask_first, send_at, the undo window), attachments, and what never to do. |
| [`nikasha`](skills/nikasha/SKILL.md) | The release gate - prove a version is stable, fast, reliable and safe before it goes out. Runs the repo's own checks and speed budgets (nikasha.toml) against the last release, puts the change through fault, soak and upgrade trials, has fresh reviewers (robustness, performance, security) and a tester take it apart through agni-pariksha until all are green on one commit, and only then lets the version tag be pushed. Use before pushing code to GitHub (the quick form) and before every release, version bump, tag, publish or deploy (the full form); and when the user asks whether something is stable, production-ready, release-ready, reliable, or tested for edge cases. |
| [`prakashana`](skills/prakashana/SKILL.md) | Write and publish a social post (LinkedIn, X) about a tool, project or anything else with something to show, with its image attached, through the user's own browser with sutradhar. Use whenever the user asks to post, announce, share or write about a tool or project on LinkedIn or X. Covers getting the facts, finding or taking the image (never from the user's real data or desktop), checking lengths and the "see more" fold with scripts/check.py, and composing, attaching and publishing on each site. |
| [`prastava`](skills/prastava/SKILL.md) | Write and send proposal and cold outreach emails that get replies - a freelancer answering a posted project or job, pitching a client, or offering a service - one mail per recipient, each tailored to their post and their business, built on the evidence (subject 3-5 words, body 90-130 plain words, the first line about them, one or two proofs with links, a small first step, one interest question, a thankful sign-off), checked against a list and sent from the right account with a test to yourself first, then followed up once or twice. Use whenever the user asks to apply to, reply to, pitch or email opportunities, leads, clients, recruiters or job posts (from WhatsApp forwards, mail, LinkedIn or a list), to write a proposal or cover email, or to plan follow-ups for them. |
| [`sahaja`](skills/sahaja/SKILL.md) | Make automated activity on the user's own accounts look and feel like the person doing it - post times that vary day to day inside the good window instead of firing on the same minute, networking volume that varies (normal, lighter, quiet days, lighter weekends) inside the limits, irregular human gaps between actions (bursts and pauses, never a metronome), sessions that start at different times, and writing that never falls into one template. Use whenever an agent or tool posts, schedules, sends connection requests, hellos or messages, likes, follows or browses on the user's behalf (Kīrti, the mitralabha/network skill, publishing), and when planning such activity. scripts/pace.py plans the times, volumes and gaps, seeded by date so a plan is reproducible. |
| [`sangam`](skills/sangam/SKILL.md) | The user's GitHub pull requests through sangam (tools mcp__sangam__*) - list PRs (review requested, the user's own, any GitHub search or the user's sangam sections), read one in full (checks, reviews, comments, files), its diff, and comment, review or merge after the user approves in a popup. Read this before the first sangam call, and whenever the user asks about PRs, reviews waiting for them, a PR's checks or diff, or wants to comment on, approve, request changes on or merge a PR. Covers PR references, accounts (the user has more than one gh account), approvals and their results, and never merging or reviewing behind the user's back with gh. |
| [`sarathi`](skills/sarathi/SKILL.md) | Work with Sārathi, the user's life system (tools mcp__sarathi__*, named sarathi_*) - who they want to become (visions, goals), the plan and each day's karma, feedback and evening reviews, deviations and the patterns learnt from them, money (budget, expenses), food and body numbers, gym sessions and programmes, style (wardrobe, outfits, skin care), books and highlights, skills and learning paths, calendar, predictions, the weekly and monthly letters, and Saṃvāda (the chat with Sārathi). Read this before the first sarathi call, and whenever the user talks about their day, plan, habits, goals, spending, food, workouts, clothes, reading or how they're doing. Covers starting with sarathi_context, which tool records what, what costs a model call, and what never to do. |
| [`shilpa`](skills/shilpa/SKILL.md) | Run every design job through the installed design plugins in a fixed order, so screens look made, not generated - pick the lane (our Spatial tools and sites, a fresh site, a React app or dashboard, one component, a motion figure), build with the right plugin (Hallmark themes, Astryx components and templates, 21st components, Hairline line figures), then gate the result (Hallmark sloplint, the unslop audit, impeccable critique, the house rules) and preview it before it goes live. Use whenever building, redesigning, restyling, auditing or polishing any website, landing page, web app, dashboard, admin panel, component, empty state, hero or illustration, and whenever the user names Hallmark, Astryx, Hairline, unslop, 21st or "the design flow". |
| [`sukti`](skills/sukti/SKILL.md) | Cut a story into its LinkedIn post and its X post, each made for its platform and its readers - the hook and the stakes before LinkedIn's "see more" fold (~140 characters on a phone), the sharpest true detail in X's first line, the share up front and exact figures only after it, results stated plainly, at most one specific question the author will answer, the blog link, no engagement bait, and never the same template twice. Use whenever a LinkedIn post, an X post or thread, or any short social post is wanted about real work (Kīrti runs it beside akarshan after the blog post is written), or to sharpen one. scripts/posts.py checks both (lengths, the fold, the link, every number against the facts, maryada's rules, variety against recent posts). |
| [`sutradhar`](skills/sutradhar/SKILL.md) | Use the user's real browser (Zen, Firefox, Chrome, Chromium, Brave) through sutradhar - open tabs, read pages, click, type, fill forms, upload, download, save PDFs, record GIFs - signed in as the user, the way they would. Read this before the first sutradhar tool call (tools named sutradhar's navigate, snapshot, act, find, screenshot, page_text, handoff…) or before running `sutradhar call`. Covers the snapshot → act loop, refs, frames and shadow DOM, forms, uploads and downloads, dialogs, waiting, the steps that are always the user's (payments, passwords, OTPs, CAPTCHAs) and what to do when a step is handed to them, approvals, Stop, real mouse and keyboard, and the CLI for agents without MCP. Use whenever the user asks to do something on a website, look something up in their browser, fill or submit a form, buy or book something, check an account, or test a web page. |
| [`tattvabodha`](skills/tattvabodha/SKILL.md) | Find a story's facts before anyone writes a word of it - every claim with the file, commit or note it comes from, every before -> after measured result as structured numbers, the counts worth telling, what is guessed, what must stay private, the kind of story and how strong it is. Use as the first stage of writing any blog post, social post, launch note or résumé line about work that was done (Kīrti runs it before every story), or whenever asked to pull the facts, numbers or achievements out of a repo, a report, notes or a conversation. scripts/facts.py checks the result and derives the shares (~80% less time) and ratios (5x) the measurements prove, which every later stage may use. |
| [`tool-identity`](skills/tool-identity/SKILL.md) | Give a Vayu tool its identity and its screen's manners - a Sanskrit name, a logo, a real Sanskrit shloka as its tag, the Spatial look (graphite glass, very round, near-white where you are), colour that means something, rounded corners, and forms that can't be changed by accident. Use whenever creating, renaming or publishing a Vayu tool, building or changing its screen, writing or changing its README, website, site.toml, logo or about screen, or checking a tool against these rules. |
| [`vagmita`](skills/vagmita/SKILL.md) | The evidence on persuasion, sales and copywriting tactics for an engineer's own content and networking - what really moves developers, managers, founders and recruiters (a true story plus exact measured numbers, closing the curiosity gap early, plain results never humblebrags, real checkable proof, giving the reusable thing away ungated, one answerable question, a rare specific shared interest, asking directly), graded by evidence, with rules per format and what backfires. Use when writing or improving a blog post, LinkedIn or X post, title, connection note, hello or cold message to make it more persuasive, and whenever "psychology", "sales tactics", "copywriting", "hooks", "CTA" or "engagement" come up. The never-list is maryada's; read it too. |
| [`vayu-tools`](skills/vayu-tools/SKILL.md) | Which of the user's own tools to reach for, and which never to confuse - dvarapala (root commands, secrets, asking the user a question), ekatva (the phone, apps on it, keeping the laptop awake), narada (Gmail, Google Chat, WhatsApp), sangam (GitHub pull requests), sutradhar (the user's real browser), darshan (showing the user a PDF, image or Markdown file), sārathi (the user's life system - plan, karma, goals, money, food, gym, style). Read this at the start of any task that touches the user's phone, mail, chat, WhatsApp, pull requests, browser, root access, a question for the user, or their life plan, and whenever you are unsure which of these tools fits. Each tool has its own skill with the details. |
| [`vega`](skills/vega/SKILL.md) | Make an app fast and prove it - measure first, then work through 31 proven speed fixes in order (skeletons, WebP/AVIF, de-duplicated and debounced requests, pagination, a CDN, background jobs, N+1 queries, compression, Redis caching, timeouts, streamed AI answers, optimistic UI, lazy images, parallel requests, indexes, OpenTelemetry tracing, SSR/SSG, code splitting, virtualized lists, pooling, browser caching, load balancing, self-hosted fonts, real-user monitoring, slow-device testing), each with how to find it, how to fix it in our stacks (Express, Mongoose, Postgres, ioredis, React, Next, Expo) and how to prove it. Use when building, reviewing or auditing any web app, API, backend or mobile app for speed, when a page, screen, endpoint or query is slow, before a launch, or when the user says slow, laggy, janky, performance, speed up, optimise, latency, Core Web Vitals, Lighthouse or load time. |
| [`vidhi`](skills/vidhi/SKILL.md) | Audit an app for six legal risks and fix them - an age gate on signup (COPPA, India's DPDP, GDPR Art. 8), self-hosted fonts instead of Google Fonts (GDPR, the Munich ruling), session replay turned off or behind consent with input masking (CIPA wiretap suits, GDPR/ePrivacy), an unsubscribe link and postal address in every marketing email (CAN-SPAM, Gmail/Yahoo one-click rules), renewal terms right next to the subscribe button (California's auto-renewal law, ROSCA), and a registered DMCA agent (17 U.S.C. 512, the Copyright Office directory). Scans the code, writes a report with file:line evidence, fixes what code can fix on a branch, and walks the user through what only they can do. Use when the user asks for a legal, compliance or privacy audit, before launching or opening signups, when adding signup, analytics or session recording, marketing email, subscriptions or payments, or user uploads, or when they mention COPPA, GDPR, DPDP, CAN-SPAM, CIPA, auto-renewal or DMCA. |
<!-- /skills -->

Settings for a skill stay on your machine, in `~/.config/vishvakarma/` (the `dsr` skill's in
`dsr.toml`, [example](skills/dsr/config.example.toml)).

## Vayu's tools

| Server | What it gives agents |
|---|---|
| [dvarapala](https://github.com/Theyashsawarkar/dvarapala) | root commands, run only after you approve each one |
| [ekatva](https://github.com/Theyashsawarkar/ekatva) | your phone: status, ring, lock, SMS and calls (asks you first), clipboard, files |
| [narada](https://github.com/Theyashsawarkar/narada) | your Gmail and Google Chat (sends ask you first) |
| [sangam](https://github.com/Theyashsawarkar/sangam) | your GitHub pull requests (comments, reviews and merges ask you first) |
| [sutradhar](https://github.com/Theyashsawarkar/sutradhar) | your real browser (Chrome, Firefox, Zen); payments, passwords and OTPs are handed to you |

## In Vayu

On [Vayu](https://github.com/Theyashsawarkar/vayu), vishvakarma is part of the
desktop: every AI agent you start, from a terminal, tmux, an editor or the
launcher, has Vayu's skills and tools from its first message.

- **Installed by [kosha](https://github.com/Theyashsawarkar/kosha)** with
  the rest of Vayu's tools (`kosha install vishvakarma`; Vayu's installer does
  it). Its `install.sh` links `~/.local/bin/vishvakarma` and the login unit and
  runs the first sync.
- **Synced at every login**: `vishvakarma.service` is one of the units Vayu's
  session starts (`sway-session.sh`'s `UNITS`), and whenever kosha
  installs or updates vishvakarma. A tool you install with kosha reaches your
  agents at the next login, or at once with `vishvakarma sync`.
- **Every Claude Code account**: [vesha](https://github.com/Theyashsawarkar/vesha)
  keeps each account in its own profile; vishvakarma gives every profile the
  tools ([ADR 6](docs/adr/0006-every-claude-account.md)).
- **Vayu's tools for agents** are its MCP servers: dvarapala (root commands),
  ekatva (your phone), sutradhar (your browser, posts to X and LinkedIn too),
  narada (mail and chat), sangam (pull requests).
  Each asks you before anything reaches other people or runs as root.
- **Vayu's rule**: a new skill or agent-facing tool goes into vishvakarma (a
  skill folder or an `mcp.toml` entry), never into one agent's config by
  hand, so every agent gets it. Vayu's `CLAUDE.md` and `AGENTS.md` say so,
  for the agents working on Vayu itself.
- **Your settings for Vayu's skills** stay on your machine, in
  `~/.config/vishvakarma/` (the `dsr` skill's in `dsr.toml`).
- **Open it**: `prefix A` in tmux (a popup), "vishvakarma" in the launcher, or
  `vishvakarma ui`; its keys are in Vayu's keybinding search (`Super+Shift+/`).
- **Check it**: `vishvakarma doctor`, or `vishvakarma` for what's there.

## License

MIT
