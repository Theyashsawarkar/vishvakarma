---
name: dvarapala
description: Ask the user, or have them approve, through dvarapala (tools mcp__dvarapala__*) - ask_user for a decision you need (one to four questions with options; it opens on the laptop and the user's phone at once), request_commands for commands that need root or that your sandbox blocks (as root or as the user), and secrets (API tokens, passwords) the user types into its window and that land in a file you read. Read this before the first dvarapala call, whenever you would ask the user a question, need sudo or root, hit a sandbox or permission block, or need a token or password. Covers when to use which, writing good questions and commands, reading the results, and what never to do.
---

# dvarapala: the user's gatekeeper

dvarapala is how an agent asks the user for something only they can give:
a decision, root, a command outside your sandbox, or a secret. Its window
opens on the laptop, and through ekatva on the phone too; the first answer
wins.

## Which tool

| You need | Tool |
|---|---|
| The user's decision (an approach, a preference, a missing detail) | `ask_user` |
| A command as root (pacman, systemctl on system units, files in /etc) | `request_commands` with `as: "root"` (needs their password) |
| A command your sandbox or a permission rule blocks, run as the user | `request_commands` with `as: "user"` and an absolute `cwd` (one click) |
| A token or password | `request_commands` with `secrets: [{path, what, why}]` |

`request_root_commands` is the older name of `request_commands`: same tool.

## ask_user

- Use it instead of any built-in question tool and instead of asking in
  the chat when the user may be away: it reaches their phone.
- One to four questions, each 2 to 6 options. `header` is one to three
  words; `question` is the whole question ending in "?"; each option a short
  `label` plus a one-line `description` of what choosing it means.
- Put the option you recommend **first** and end its label with
  ` (Recommended)`. `multiSelect: true` only when several really can apply.
- Results: `answered` (the labels picked, and `text` when they typed their
  own words: read it, it may override the options), `dismissed` (they closed
  it), `timeout` (nobody answered in 10 minutes). On dismissed or timeout,
  don't ask the same thing again at once: carry on with the safest choice
  and say which, or ask in the chat.
- Ask only what you can't settle from the code, the request or a sensible
  default. Never ask "should I proceed?".

## request_commands

- One entry per command, each with a one-line `why` the user reads before
  ticking it. Add a `reason` for the whole request.
- Commands run with `bash -c`, **no stdin**: use non-interactive flags
  (`pacman --noconfirm`, `apt-get -y`). Root commands run from `/`; give
  absolute paths.
- They run in order and stop at the first failure. Read each result's
  `state` (ok / failed / skipped / declined / not_run), exit code and
  output, and tell the user what happened.
- `as: "user"` runs in a filtered environment, not yours: pass what a
  command needs on its command line.
- The user may tick only some: respect a declined command, never retry it
  unasked, and never use another route to get the same effect.

## Secrets

- Never ask the user to paste a token or password into the chat, and never
  ask them to run `read -s`. Send `secrets: [{path, what, why}]`: they type
  it into dvarapala's window; it's saved to `path` (0600, in their home,
  never inside a git repository) before your commands run. You learn only
  whether it was saved; read it from the file.
- Never print, log, commit or send a secret anywhere.
