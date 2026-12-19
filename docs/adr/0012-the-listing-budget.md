# 12. The listing budget: list what must trigger, name the rest

**Status:** Accepted  
**Date:** 2026-12-19

## Context

Claude Code puts every skill's name and description in the system prompt, within a budget of 1% of the context window (`skillListingBudgetFraction`). Past it, it keeps every name but drops the descriptions of the least-used skills. `claude -p /skill-doctor` on this machine showed that new skills (vega, vidhi, visualize, the design sources) had lost their descriptions: they couldn't trigger on their own, which is the whole point of a door skill. Raising the budget makes every turn of every session dearer, and measured with `ccusage`, 98.7% of tokens are already the context re-read each turn.

## Decision

- The stack says how each skill is listed: `[skills.NAME] listing = "on" | "name-only" | "user-invocable-only" | "off"`, written into `skillOverrides` under ADR 4's rule. Plugin skills can't be overridden (Claude Code manages them per plugin); skills synced from claude.ai can.
- A skill that something else calls by name (Kīrti reads its writing skills' SKILL.md itself; shilpa names its lanes' skills) is listed `name-only`. A skill that can't work in the terminal is `off`. The doors and everyday skills stay `on`.
- Rules that only matter for some files become path-scoped rules (`[rules.NAME]`) instead of lines in CLAUDE.md; hooks that only inform (tmux's capsule) run `async`.

## Consequences

- The skills that must trigger keep their descriptions within the default budget; the listing's cost went from ≈ 7.7k to ≈ 6.2k tokens (doctor's estimate) with nothing removed.
- Deciding a skill's listing is a measurement, not a guess: re-run `/skill-doctor` after a few weeks of use and move never-used skills to `name-only`.
