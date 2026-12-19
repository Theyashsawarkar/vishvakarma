# 14. Self-tuning: safe changes on its own, risky ones to the user

**Status:** Accepted  
**Date:** 2026-12-19

## Context

ADRs 9-13 made the stack declared, measured and logged, but it still waited for a person: a new project got its packs only after `vishvakarma use`, a source stayed behind until `vishvakarma update`, the listing was tuned by reading `/skill-doctor`, and a problem was seen only by whoever ran doctor. The user asked for it to run and tune itself.

## Decision

- **Packs at session start**: with `[auto] packs` (default on), vishvakarma adds its own SessionStart hook (matcher `startup`, async) running `vishvakarma use --auto --quiet`: outside a git repo, or with nothing new, it returns at once and prints nothing.
- **A daily run** (`vishvakarma daily`, the timer): snapshot; updates: a change whose vetting (ADR 9) found nothing risky is taken, recorded and synced; a risky one stays pinned, is recorded, and the user gets one notification per upstream commit; listing: after `unused_days` of snapshots with skill use, a skill used by nobody (not a plugin's, not one stack.toml sets, not in `keep`, which always holds the doors) is listed by name only, and listed in full again once used; health: doctor's problems become one notification, repeated only when they change; then the trail, stack.lock and auto.toml are committed and pushed.
- What vishvakarma decides on its own goes to `auto.toml`, a layer between the fragments and stack.toml: the user's file always wins, and every decision is on the trail (ADR 13).

## Consequences

- Day to day the stack needs no one; the user is asked only for what must stay theirs: code that adds hooks, servers, install scripts, network calls or binaries, sign-ins, root installs.
- Name-only is the strongest automatic step: a skill is never turned off or removed on its own.
- `[auto]` turns any part off.
