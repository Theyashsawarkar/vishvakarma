# 15. Every project gets its packs and guidelines

**Status:** Accepted  
**Date:** 2026-12-19

## Context

Packs (ADR 10) carried skills and plugins, and only reached a repo when someone ran `use` or a session started there (ADR 14): of about 50 repos, two had packs. Packs existed only for mobile, react and mongo, so Python, Go, container, cloud and plain web projects got nothing, and no pack carried guidelines (API design, accessibility, security, testing). Research (2026-12-19) found no vendor-official API-guidelines skill and recommends path-scoped project rules for stack-specific guidance; Claude Code's docs and a live test showed a path-scoped rule linked from outside the repo is not loaded, and project rules apply only in trusted folders.

## Decision

- vishvakarma ships `defaults.toml` (the lowest layer) with packs for common stacks recognised by dependencies and files, and `rules/*.md` guideline rules each pack carries.
- A pack's rules are **copied** into the project's `.claude/rules` with a marker line, kept out of git by `.git/info/exclude`, refreshed by every sync, removed when the pack goes; a rule without the marker is the project's own and is never touched.
- `[projects] roots`: the daily run walks them for git repos (and worktrees) and turns on what each one's stack calls for.
- A weekly scout lists well-starred skill and plugin repos the stack doesn't have; it never installs (adoption stays a vetted, recorded choice).

## Consequences

- Every repo, existing or new, gets the right skills, plugins and guidelines within a day (or at its next session start), with nothing to run.
- Guidelines cost nothing until a matching file is touched.
- The defaults are generic and public; house rules stay in fragments and the user's stack.
