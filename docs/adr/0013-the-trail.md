# 13. The trail: every change logged, every day measured

**Status:** Accepted  
**Date:** 2026-12-19

## Context

vishvakarma now changes a lot on its own (syncs at login, plugins on and off, pins moved, projects given packs), and the setup was tuned from measurements (ADR 12). Without a record, a later question ("when did this plugin turn on, and who did it?", "did the listing change save anything?", "what did last month cost, and which skills were never used?") has no answer, and decisions drift back to guesses.

## Decision

- **Changes** are appended to `changes.jsonl`, one JSON object per action that changed or failed something: time, host, version, who ran it (systemd, an AI agent, a terminal, a script), the command line, the working folder, the stack's git revision, and the changes per agent or project. Updates record the pin's old and new commit and what vetting flagged, also when the update is declined. A no-op writes nothing, so login syncs don't bury the real changes.
- **A daily snapshot** (`daily/YYYY-MM-DD.json`) records the setup's state and, when installed, yesterday's spend from ccusage and each skill's 7-day use from `claude -p /skill-doctor`. A user timer takes it after midnight and commits it.
- Both live in `[log] dir`; pointed inside the private stack repo, git keeps the history, with nothing else to run. Without it they stay in `~/.local/state/vishvakarma/log`.
- This is data, not diagnostics: errors still go to stderr and the journal (Vayu's rule), and writing the trail never stops the work it records.

## Consequences

- `vishvakarma log` answers "what changed and why"; `vishvakarma stats` answers "is it getting better": always-on tokens, cost, cache-read share, sessions, most and never-used skills.
- Spend figures are ccusage's API-price estimates from Claude Code's local logs; on a subscription they measure usage, not a bill.
- Snapshots name project folders and skills: the log dir belongs in a private repo.
