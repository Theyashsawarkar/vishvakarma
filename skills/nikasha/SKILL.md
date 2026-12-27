---
name: nikasha
description: The release gate - prove a version is stable, fast, reliable and safe before it goes out. Runs the repo's own checks and speed budgets (nikasha.toml) against the last release, puts the change through fault, soak and upgrade trials, has fresh reviewers (robustness, performance, security) and a tester take it apart through agni-pariksha until all are green on one commit, and only then lets the version tag be pushed. Use before pushing code to GitHub (the quick form) and before every release, version bump, tag, publish or deploy (the full form); and when the user asks whether something is stable, production-ready, release-ready, reliable, or tested for edge cases.
---

# Nikaṣa: the touchstone

*Nikaṣa* (निकष) is the stone a goldsmith rubs gold on to see whether it is
gold. Nothing we make goes out until it has left its mark here.

It owns the **gate**. The work is done by skills that exist: the panel and
its ledger are `agni-pariksha`'s, finding and fixing slowness is `vega`'s,
security is the installed reviewers'. Don't repeat them; run them.

## Which form

| What is going out | Do |
| --- | --- |
| A push of ordinary commits | **Quick:** `nikasha.py run --quick`, then read your own diff once against `references/trials.md` (only the sections it touches). |
| A release, tag, publish or deploy | **Full:** all the steps below. |
| Only words or pictures changed (no code) | The checks alone, and say so: `gate --no-panel "docs only"`. |

```sh
N="$(vishvakarma path nikasha)/scripts/nikasha.py"   # or this skill's folder
```

## 1. Make the release commit first

Bump the version, write the changelog, build what is committed. The gate
passes **one commit**; a bump made afterwards is an unproven commit.

## 2. The repo's touchstone: `nikasha.toml`

If the repo has none, write it: the checks a machine can repeat, and the
speeds its users feel. Keep it short, every line earning its time.

```toml
[[check]]
name = "unit"
run = "pnpm test"
quick = true            # also part of the quick form
timeout = 300           # seconds (default 600)

[[measure]]
name = "start"
run = "node tests/bench/start.mjs"   # its last line is the reading
unit = "ms"
runs = 5                # the median counts
max = 800               # never above this
worse = 20              # percent it may lose against the last release
noise = 10              # a loss smaller than this (in units) is noise
```

Measure what a user waits for or pays for: start, a common action, stop,
memory after an hour's work, CPU while idle, size on disk. Every measure
needs a `max`. A stop time belongs in every daemon's file.

## 3. Trials

Read `references/trials.md` and run the ones this program can fail: faults,
soak, stop and restart mid-work, two at once, upgrade from the last release
with its real data, and going back. A trial that finds something becomes a
test in the repo, then the fix.

**A test that was never seen failing proves nothing.** For each bug: run the
new test on the unfixed code and watch it fail for the right reason, then on
the fix. Feed it what the real other side sends (record it), not what you
imagine it sends.

## 4. Fresh eyes

Run `agni-pariksha` with these lenses (add ui, a11y or docs when they
changed), and tell every agent what changed since the last release:

```sh
python3 "$(vishvakarma path agni-pariksha)/scripts/ledger.py" init --kind <kinds> --lenses code,robustness,performance,security
```

Give each reviewer its section of `references/trials.md` with its lens. They
didn't write the code, so don't tell them what you believe is fine. On a
small machine, run the tester's trials and the benchmarks one at a time:
a loaded machine measures the load.

Keep the rounds few. Every fix makes the commit new, so:

- Collect every agent's answer on one commit, then change once.
- Two findings in one rule mean the rule is wrong: state the principle and
  fix that, or the next small fix opens the next hole.
- Then ask each agent only about the diff, on the new commit.
- Release several small tools with one panel: five agents, a ledger per repo.
- Clear the agents' test copies between rounds; `/tmp` is often memory.

## 5. The gate

```sh
python3 "$N" run      # every check and measure, on a clean tree
python3 "$N" gate     # PASSED only if all of it, and the panel, is green on HEAD
```

A pass is remembered by commit, and its readings are the next release's
baseline. The pre-push hook refuses a `v*` tag on a commit that never passed
(in repos with a `nikasha.toml`).

Then release what passed, that commit. After it is out: install it the way a
user does, run it once, and watch its log for errors.

## Report

What ran, what it found, before → after for each measure, what was not
tested and why. A failed or skipped check is said first.

## Never

- Never raise a budget, loosen a check or delete a test to pass. A budget
  that is wrong is changed in its own commit with the reason.
- Never call a check passed that was skipped or run on another commit.
- Never test on the user's accounts, data or screen.
- Never run a `nikasha.toml` you haven't read in a repo or PR that isn't
  yours: its lines are shell commands.
- Never push past the hook with `--no-verify`.
- A pass is not permission: releasing still needs the user's OK.
