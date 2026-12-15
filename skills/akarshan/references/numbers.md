# Saying a number

## Up front: the share; in the story: the figures

Titles, hooks and covers show the share or the ratio; the exact before → after
is the payoff in the middle of the post. Every share is worked out from two
measured numbers on one fact line (`hooks.py derive` lists them) and read
modestly.

## Which form

| Change | Hero (cover, title) | Also true | Never |
|---|---|---|---|
| CI 39–42 → 7.9 min | ~80% less waiting | 5x faster · 31 min less | "80% faster" |
| Server $96 → ~$22 a month | 77% less a month | $880+ saved a year | "4.4x cheaper" |
| Animation 24 → 60 fps (a rate) | 2.5x the frame rate | +150% frames | "150% faster" |
| A server 78 MB → 2 MB | 39x smaller | 97% smaller | "97% smaller" as the hero |
| Popup 48–68 → 26 ms | ~2x faster | 46% less time | "2.6x faster" (the slow end) |
| Failures 2 of 4 runs → 0 | 0 failures (was 1 in 2) | | "100% more reliable" |

The rule of thumb:

- **Under 2x:** a share ("46% less time", "+25% throughput").
- **2–10x:** "Nx" or "N% less".
- **Past 10x, or a count:** the absolute is the hero, the ratio a label.
- **A well-known threshold** (60 fps, under a second, $0): the absolute.
- **Money:** a year's saving in the title (bigger, and true with "/yr"); per month on the cover.

## Speed and time are different

- Speed-up = old time ÷ new time. 40 → 8 min is a **5x speed-up**, **80% less
  time**, and **+400%** in speed terms.
- "80% faster" read literally means 1.8x. Engineers notice: a Mozilla engineer
  on the GCC list saw "75% faster" heard as 1.75x when it meant 4x (Nethercote),
  and CPython's release notes changed their wording for the same reason.
- So, for a duration: "% less time" or "Nx faster". For a rate (fps, requests per
  second): "Nx" or "+N%". Set `"metric": "rate"` in the spec when a rate changed.
- Never "Nx cheaper" or "N times less": they're ambiguous. Say "a quarter of the cost".

## Modest by default

- A range ("39–42 min") counts from its end nearer the other number (39, not 42).
- A share may round to the nearest unit (79.7% as ~80%); to 5, 10 or one
  decimal only down (77.1% → 75%, never 80%).
- Use "~" for a rounded share.
- Credit a share only to what caused it: if two changes made CI 80% faster,
  the bug alone didn't.
- A relative number alone looks bigger than it is (Cochrane review of 35
  studies: relative framing is no better understood, but feels bigger and
  persuades more). That's why the exact before → after must appear in the post.

## Why the share up front

- **Bigger numerals feel bigger** (the numerosity heuristic, Pelham et al. 1994).
- **A ratio is felt more than a difference** (Quattrone & Tversky 1988).
- **A precise figure reads as measured** (Jerez-Fernandez et al. 2014), so the
  exact one, revealed in the story, earns trust where the reader is already
  committed.
