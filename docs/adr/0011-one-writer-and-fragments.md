# 11. One writer for Claude Code's settings, and fragments

**Status:** Accepted  
**Date:** 2026-12-19

## Context

`~/.claude/settings.json` had three writers: Claude Code itself, plugin installs, and Vayu's `claude-hooks-install.sh` (jq). Hooks, plugins and marketplaces drifted from what anyone had decided, and nothing recorded who added what. Vesha profiles link the same settings and skills folders, so a sync wrote them twice, and an atomic write through a profile's symlink would have replaced the link with a copy.

## Decision

- vishvakarma owns, under ADR 4's rule, the declared `hooks`, `enabledPlugins`, `extraKnownMarketplaces`, `pluginConfigs` and `[claude]` keys: it adds and removes only what its state records; an identical hook already there is adopted, not doubled; a different value of the user's for a `[claude]` key wins.
- Other tools declare their part in a **fragment**, `~/.local/share/vishvakarma.d/<tool>.toml`, in stack.toml's form; the user's stack.toml wins key by key. A package installer drops the fragment; dotfiles' hooks are the first (`claude-hooks-install.sh` is retired).
- A sync writes each real file once (profiles sharing `~/.claude`'s folders are skipped after the first), and writes go through symlinks to their target.

## Consequences

- One place to read what's in settings.json and why; a new Vayu tool adds hooks, skills or servers by shipping a fragment, with no edit anywhere else.
- Plugins are installed with Claude Code's own `claude plugin` commands; vishvakarma only decides which are on where.
