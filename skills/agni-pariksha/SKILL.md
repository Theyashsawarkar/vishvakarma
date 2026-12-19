---
name: agni-pariksha
description: Put an application through a trial by fire - a panel of perfectionist reviewer agents (UI/UX, code, robustness, plus security, performance, accessibility or docs when they apply) review it in parallel, every finding is fixed, then a perfectionist tester agent runs and breaks the whole thing, and the loop repeats (reviewers, fix, tester, fix) until every one of them gives a green signal on the same commit. Works for any kind of application - CLI, TUI, desktop GUI, website, web app, mobile app, API or service, library, browser extension. Use when the user asks to review, audit, harden, polish or test a tool or app "from every angle", "until it's perfect", with several agents, a review loop or a green signal from everyone, or names agni-pariksha; and as the door for any smaller review (a diff, security, a design doc, speed, looks), to pick the one right tool.
---

# Agni-parīkṣā: a trial by fire

You are the **orchestrator**. You don't review; you run the panel, judge the
findings, make the fixes (or have them made) and keep the ledger. The loop:

```
recon ─▶ ┌─ reviewers (parallel) ─▶ fix ─▶ re-review the red ones ─┐
         │        ▲                                               │ all green
         │        └──────────────── fix ◀─ red ─ tester ◀─────────┘
         └─ done when reviewers AND tester are green on one commit
```

Every agent is a perfectionist: it reports everything a meticulous senior
engineer, designer and QA lead would insist on before shipping, and says
GREEN only when it would put its own name on the result.

## 0. Recon (you, before any agent)

1. Read the target's `CLAUDE.md` / `AGENTS.md` / README / `CONTRIBUTING`,
   its test and lint commands, and its rules about what must never be touched
   (real accounts, real posts, the user's screen, production data). Those
   rules bind every agent: copy them into every prompt.
2. Name the **kind** of application (one or more): `cli`, `tui`, `gui`
   (desktop window), `web` (site or web app), `mobile`, `api` (server,
   daemon, MCP), `library`, `extension`. It picks the lenses and how the
   tester drives it (`references/lenses.md`).
3. Find how to **run it safely**: a demo mode, made-up data, fakes for
   outside services, a headless screen, an emulator, a throwaway HOME or
   database. If none exists and the tester will need it, building it is the
   first fix.
4. Make sure the tree is clean (`git status`): commit or stash the user's
   own work first (ask if it isn't yours). Every round's fixes are commits,
   so a bad fix can be dropped alone.
5. Start the ledger (keeps the loop's state across rounds and context resets):

```sh
L="$(vishvakarma path agni-pariksha)/scripts/ledger.py"   # or this skill's folder
cd ~/code/app    # every ledger command works on the git repo it runs in (or --target DIR first)
python3 "$L" init --kind gui,cli --lenses ui,code,robustness
```

It lives in `~/.local/state/agni-pariksha/<target>/ledger.json` (never in
the repo). `python3 "$L" status` prints where the loop stands at any time.

## 1. The panel

Pick the lenses from the kinds (`references/lenses.md` has each lens's
checklist per kind). Always **code** and **robustness**; **ui** for anything
a person looks at (cli and tui included: their output, keys and errors are
the UI); then **security** when it touches the network, credentials, other
people's input or a shell; **performance** for long-running or interactive
things; **a11y** for gui, web and mobile; **docs** when the tool has users
other than its author. The user may add or drop lenses.

**The specialist tools each lens hands its agent** (when they're installed;
the stack's `security` and `design` packs carry them):

| Lens | Tools |
| --- | --- |
| code | `/code-review`; `/ponytail-review` for what to cut |
| security | `insecure-defaults`, `sharp-edges`, `static-analysis` (Semgrep, CodeQL), `supply-chain-risk-auditor` for dependencies, `differential-review` for a diff, `/security-review` |
| performance | `vega` and its `scripts/scan.py`, with its baseline-first rule |
| ui, a11y | `shilpa`'s gates: Hallmark `sloplint --render`, `/unslop:audit`, `impeccable` critique, `web-design-guidelines` |
| docs, design docs | `/egm:egm-review` (reviewers with fresh context) |
| legal (sign-ups, email, payments, uploads) | `vidhi` and its scanner |

Spawn one agent per lens **in parallel, in one message**, read-only (they
report; they never edit), with the prompt from `references/prompts.md`:
its lens, its checklist, the target's rules, how to run it, the decisions
so far (`ledger.py brief <lens>`) and the exact JSON to return. Give UI
reviewers a way to *see* the screens (screenshots from the headless run,
the demo, the mockups), not just the code.

## 2. Judge and fix

For each round, record every agent's JSON:

```sh
python3 "$L" record --agent ui --round 1 --file /tmp/…/ui.json
```

Then go through the open findings (`ledger.py open`):

- **Verify** each one: read the code, reproduce it. A finding that's wrong
  is `resolve ID --status rejected --note "why"`; the note goes back to that
  agent next round so it isn't raised again.
- **Fix** the real ones, the most severe first; root causes, not symptoms;
  a test for every bug that a test can catch. Big rounds can be split across
  fixer agents by area (never two on the same files); you still review
  their diffs.
- A finding that contradicts a **decision the user made** (a design they
  chose, a rule in their CLAUDE.md) is `wontfix` with that reason, and
  `decide "…"` records it so no agent re-raises it. Never undo a user's
  choice because a reviewer disliked it; if the reviewer has a strong case,
  ask the user.
- Run the target's tests and linters after the fixes; commit
  (`agni-pariksha round N: …`). Then `resolve ID --status fixed`.

Re-review: send the commit to every agent that was red, with the list of what
was fixed and rejected. Repeat until all reviewers are green on one commit.
An agent turned green stays green unless a later change touches its ground;
the gate (below) asks for the final commit in the end anyway.

## 3. The tester

When the reviewers are all green, spawn **one tester** (prompt in
`references/prompts.md`). It reviews nothing; it *uses* the application,
the way its users would and the way they'd break it:

- runs the full test suite and linters, and reads what they don't cover;
- exercises every command, screen, button, key, endpoint and flag in a safe
  harness (headless screen, emulator, throwaway data), happy path first,
  then wrong input, empty and huge data, unicode, slow or missing services,
  interrupted runs, two at once, a second run (idempotence), upgrades from
  old data;
- writes the tests it wishes existed (into the repo's test folder) for every
  bug it finds, failing as they should, and says which.

Record it as `--agent tester`. Fix its findings as in step 2.

## 4. Loop

After the tester's fixes, **all** reviewers look again (the fixes may have
hurt the code or the UI), then the tester again. The trial ends when, on one
commit with a clean tree, every reviewer and the tester say GREEN:

```sh
python3 "$L" gate   # exit 0 and "PASSED" only then
```

`ledger.py` refuses a GREEN that still lists a blocker, major or minor
finding (nits may stay), and the gate checks every verdict is on HEAD.

**Stop and ask the user** instead of looping when: a round finds more than
it fixes twice running; the same finding comes back after two fixes; a fix
needs a design decision, a new dependency, or anything outward-facing (a
push, a release, a post, a message); or `--max-rounds` (default 8) is hit.

## 5. Report

Tell the user: rounds run, what each lens found and what was fixed (counts
by severity, the notable ones in a line each), what was rejected or left as
wontfix and why, the commits, and the gate's result. `ledger.py summary`
prints the table. Pushing or releasing is the user's call unless they
already said to.

## Never

- Never let a reviewer edit, or the tester touch real accounts, real data,
  the user's screen or anything outward-facing; their prompt says so.
- Never mark a finding fixed without the code change and a passing run.
- Never weaken a test, a lint rule or a check to get a GREEN.
- Never accept GREEN on a commit older than HEAD.
- Never "fix" by deleting the feature that had the bug.

## A smaller review: pick one tool, not all

agni-pariksha is the door for reviews. When the user wants one review, not
a trial by fire, route it instead of running everything:

| Asked for | Use |
| --- | --- |
| review this diff / PR | `/code-review` (or `differential-review` when it touches auth, money or input handling) |
| what can I delete, simplify this | `/ponytail-review` (or `/ponytail-audit` for the whole repo) |
| is this secure | `/security-review`, then the security lens's tools for what it flags |
| review my design doc / plan / spec | `/egm:egm-review` |
| is it fast | `vega` |
| does it look right | `shilpa`'s gates |
