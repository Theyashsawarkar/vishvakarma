# 9. A declared stack, pinned in a lock

**Status:** Accepted  
**Date:** 2026-12-19

## Context

Beyond Vayu's own skills and servers, agents gained third-party skills (git clones nobody pinned), Claude Code plugins and marketplaces, a remote MCP server, CLIs those skills need, and Claude Code settings. None of it was written down: it lived in `~/.claude/settings.json` (which Claude Code rewrites), in loose folders, and in memory. It couldn't be rebuilt on another machine, reviewed, or kept in git, and every upstream update was taken blind, while a skill or plugin can run code (hooks, MCP servers, install scripts) in every session.

## Decision

- Everything an agent gets beyond Vayu's store is declared in `~/.config/vishvakarma/stack.toml`: `sources` (a git repo and the skill folders in it), `plugins`, `servers` (now also remote, by `url`), `tools`, `overrides`, `packs`, `hooks` and `[claude]` settings.
- `stack.lock` (beside it, written by vishvakarma) records the exact commit of every source. `sync` clones a new source, locks it at its tip once, and from then on only ever checks out the locked commit (and runs its `setup`, once per commit).
- `vishvakarma update [NAME]` fetches upstream and **vets the change before moving**: the files it touches, and every added line that brings hooks, MCP servers, install scripts, shell pipes, binaries, new network calls, `eval` or secret reads. It moves the pin only when the user accepts (or passes `-y` after reading).
- Stack sources are a third origin between Vayu's skills and the user's own; the user's still win on a name clash. A source's folder may be named differently from its skill: it's linked under the skill's own name.
- `overrides` replace a skill's description without forking it: sync writes a folder whose `SKILL.md` carries the new description and whose other entries link to the original, so upstream updates never undo it.

## Consequences

- The whole setup is two text files the user keeps in a (private) git repo, and `vishvakarma sync` rebuilds it anywhere.
- Updates are deliberate and reviewed; nothing new runs because upstream changed.
- Sources live in `~/.local/share/vishvakarma-sources/`, a cache rebuilt from the lock.
