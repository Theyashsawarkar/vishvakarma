# Lenses

Each lens below is one reviewer. Every reviewer works through its whole list
for the kinds the target is, and anything else a perfectionist in that role
would catch.

## ui (UI and UX)

All kinds:
- Can a first-time user tell what it is, what it's doing and what to do next?
  Every state has a screen: empty, loading, partial, error, offline, huge.
- Wording: plain, consistent, verb-first actions, no jargon or internal names,
  errors that say what happened and what to do.
- Consistency: one name per thing, one way per action, same keys and
  placement everywhere; matches the platform and the family's design rules.
- Feedback: every action shows it happened (or why not); nothing silent;
  destructive actions confirm or undo.
- Discoverability: help, key sheet, defaults that are right for most people.

By kind:
- **cli**: `--help` complete with examples; exit codes; stdout for data,
  stderr for talk; `--json` or plain parseable output where useful; no colour
  when not a TTY; progress for long runs; errors on bad flags name the flag.
- **tui**: every key shown or findable; focus always visible; resize to
  80x24 and to huge; no flicker; Esc/q behave; colours mean something.
- **gui / web / mobile**: layout at small and large sizes; alignment and
  spacing on a grid; typography scale; contrast; hit targets; hover, focus,
  pressed and disabled states; motion that helps, not decorates; keyboard
  use; look screen by screen at real renders, not just the code.
- **api / library**: names, argument order, defaults, errors as the user of
  the API meets them; docs and examples that run.

## code

- Correctness first: logic errors, off-by-ones, wrong conditions, races,
  resource leaks, unhandled cases, wrong assumptions about inputs.
- Structure: each module one job; no duplicated logic; no dead code, unused
  flags or stale comments; names that say what things are.
- Simplicity: the least code that's right; no needless layers or cleverness.
- Data: schema, migrations, transactions, one writer, timezones and encodings.
- Tests: do they test behaviour, cover the risky paths, run fast and
  isolated (no real network, screen, accounts)? Missing tests are findings.
- Project rules (its CLAUDE.md, linters, style) all followed.

## robustness

- Every outside call can fail, hang or return junk: network, subprocess,
  files, databases, other services. Is each one timed out, checked and
  reported, with a sane state after?
- Input from people and from the outside world: empty, huge, unicode,
  malformed, hostile.
- Interruption: Ctrl-C, kill, power loss mid-write (atomic writes), crash
  recovery, half-finished runs resumed or cleaned up.
- Concurrency: two instances, timers firing while the user acts, locks.
- Time: clocks, timezones, DST, midnight, leap days, long uptime.
- Upgrades: old data, old config, missing config, a missing dependency.
- Idempotence: running twice does no harm (never double-sends).

## security (when it applies)

Secrets kept out of code, logs and repos; injection (shell, SQL, HTML,
prompt injection from content it reads); file permissions; what it trusts
from the network or other people; least privilege for any agent or token.

## performance (when it applies)

Startup time; work on the UI thread; polling where an event would do;
memory growth over hours; N+1 queries; big data sets; battery and wakeups.

## a11y (gui, web, mobile)

Keyboard-only use; focus order; screen-reader names and roles; contrast
(4.5:1 text); text scaling; reduced motion; colour never the only signal.

## docs (when it applies)

README says what it is, installs and runs as written; every command, key and
setting documented and current; changelog; screenshots current.

## How the tester drives each kind

- **cli**: run every command and flag in a throwaway HOME with fakes for
  outside services; check exit codes and output.
- **tui**: a throwaway tmux server (`tmux -L test`), send keys, capture panes.
- **gui**: a headless compositor or X server (the project's harness if it has
  one), never the user's screen; screenshots of every state.
- **web**: a local server with made-up data, a headless browser
  (Playwright/Chromium) in a throwaway profile; every page, form and button.
- **mobile**: an emulator with demo data; both themes; small and large screens.
- **api**: start it on a free port with a throwaway store; call every
  endpoint with good, bad and hostile input.
- **library**: write small programs against its public API.
- **extension**: a throwaway browser profile with the unpacked extension.
