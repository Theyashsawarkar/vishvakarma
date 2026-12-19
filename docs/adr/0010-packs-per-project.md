# 10. Packs, everywhere or per project

**Status:** Accepted  
**Date:** 2026-12-19

## Context

Every skill's description and every enabled plugin is in the context of every session. With 109 skills the descriptions alone cost about 14k tokens before a word was typed, and many only matter in some projects (Expo's 24 skills plus an MCP server in a repo with no app; MongoDB's in a repo with no database). Turning them off everywhere loses them where they matter.

## Decision

- Every skill, plugin and server belongs to a **pack** (`core` unless declared). `core` and packs marked `always` are on everywhere; `vishvakarma pack NAME on|off` changes that (kept in `packs.toml`).
- Other packs come on **per project** with `vishvakarma use [PACK...]` (no names: the packs whose `detect` rules match the project's dependencies or files). For Claude Code that means: the pack's skills linked into the project's `.claude/skills/`, its plugins enabled in `.claude/settings.local.json` (Claude Code honours a project's `true` over the user's `false`), its servers in `~/.claude.json`'s entry for the project.
- All of it is kept out of git by a marked block in `.git/info/exclude`, so work repos stay clean; `use --off PACK` takes it back, and every `sync` refreshes the projects it knows.
- `vishvakarma doctor` reports the always-on description cost against `[budget]`.

## Consequences

- A session carries what the project needs: on this machine the always-on descriptions went from ≈ 14k to ≈ 7.7k tokens.
- Project scope is Claude Code's only; other agents get the packs that are on everywhere.
