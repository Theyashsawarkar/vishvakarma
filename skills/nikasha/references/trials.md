# The trials

Each line has broken something real. Take the ones that apply; for each,
make it happen and watch, don't reason about it.

## Reliability

**Stopping**
- Stop it idle, busy, and with every kind of client connected. Time it.
  A daemon that takes seconds to stop holds up every shutdown.
- Which requests never get an answer (subscriptions, long polls, streams)?
  They must not count as unfinished work.
- SIGKILL in the middle of each write. Does the next start work, and is
  nothing half done believed to be done?

**Restarting**
- Restart it under a client in the middle of a job. Does the client find out,
  reconnect, and carry on or fail cleanly? Nothing sent twice, nothing lost.
- What state lives only in memory, and who believes it after a restart?
  Ids that start again from 1 meet old ones.

**The other side**
- Every outside call: refused, hanging, slow, cut off half-way, wrong shape.
  Each has a time limit, and the limit is tested.
- After a time limit, did the action happen or not? Say "unknown", check, and
  only then try again. Anything that can't be undone happens at most once.
- The other side is newer: an unknown message, field or protocol version.
- Success is what the other side shows afterwards, not that no error came.

**More than one**
- Two copies, two clients on one resource, a timer firing while a person acts.
- A queue: full, a job that never ends, a job whose client left, the order
  after a crash, one bad job blocking the good ones.

**Time**
- Midnight, month end, **New Year**, DST, a clock that jumps, sleep and wake
  (a timer due during sleep), a week of uptime.

**The machine**
- Disk full, a read-only folder, no network at start, network back later,
  low memory, a cold start right after login.

## Performance

- Compare with the last release on the same machine, same data, nothing else
  running. Median of several runs; note the spread.
- Numbers got worse everywhere? Look at the machine first (on battery it can
  be half as fast): run the old and the new build in turns before blaming code.
- Start and first useful answer, cold and warm. A common action, end to end.
- Idle: CPU over a minute, wakeups, timers. Doing nothing should cost nothing.
- Soak: the common action some thousand times. Memory, open files, sockets,
  listeners, child processes and temporary files must level off.
- Ten and a hundred times the usual data. What grows faster than the data?
- Work nobody needs: the same thing asked twice, waits of a fixed length
  where an event exists, output nobody reads (for agents: tokens).

## Security

Use the installed reviewers (`differential-review` for the change,
`insecure-defaults`, `sharp-edges`, `supply-chain-risk-auditor` for new
dependencies). Ask besides: what can a page, message or file written by a
stranger make it do? Who can reach its socket or port? What does its log keep?

## Release

- Install from the published files on a clean HOME, by the README.
- Upgrade over the last release with its data and settings, while running.
- Go back to the last release: does it still read the data?
- Parts that update at different times (daemon and extension, server and app):
  the old one with the new one, both ways round.
