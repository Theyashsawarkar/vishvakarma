#!/usr/bin/env python3
"""sahaja: human-like timing for activity on the user's own accounts, seeded by date.

  pace.py post-time DAY [--window HH:MM-HH:MM] [--quarter]
  pace.py day-plan DAY --limit N [--week-left N]
  pace.py gaps N [--seed S]
  pace.py session DAY [--window HH:MM-HH:MM]

Standard library only. Every plan is drawn from random.Random seeded by the day and the kind of plan: the same
day gives the same plan, another day a different one.
"""
import argparse
import hashlib
import math
import random
import sys
from datetime import date, datetime, time


def _rng(*parts):
    seed = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return random.Random(int.from_bytes(seed[:8], "big"))


def _day(d):
    return d if isinstance(d, date) else date.fromisoformat(str(d))


def _hm(s):
    h, m = map(int, s.split(":"))
    return h * 60 + m


def post_time(day, window="09:15-11:15", quarter=True, recent=()):
    """When a post goes out on `day`: inside the window, weighted toward its middle (a triangular draw), on a
    quarter hour when `quarter` (X's scheduler), and never the same as the last two days' times (`recent`)."""
    d = _day(day)
    lo, hi = (_hm(x) for x in window.split("-"))
    rng = _rng("post", d.isoformat(), window)
    taken = {t.strftime("%H:%M") if isinstance(t, (datetime, time)) else str(t) for t in list(recent)[-2:]}
    for _ in range(40):
        m = rng.triangular(lo, hi, (lo + hi) / 2)
        m = int(round(m / 15) * 15) if quarter else int(m)
        m = max(lo, min(hi, m))
        t = time(m // 60, m % 60)
        if t.strftime("%H:%M") not in taken:
            return datetime.combine(d, t)
    return datetime.combine(d, t)


def day_volume(day, limit, week_left=None):
    """How many networking actions on `day`: most days 70-100% of the limit, some lighter, now and then a quiet
    day, weekends lighter; never past the day's limit or what the week has left."""
    d = _day(day)
    rng = _rng("volume", d.isoformat(), limit)
    r = rng.random()
    if r < 0.08:
        share = rng.uniform(0, 0.15)          # a quiet day
    elif r < 0.33:
        share = rng.uniform(0.4, 0.65)        # a lighter day
    else:
        share = rng.uniform(0.7, 1.0)         # a normal day
    if d.weekday() >= 5:
        share *= rng.uniform(0.35, 0.7)       # weekends are lighter
    n = int(math.floor(limit * share))
    if week_left is not None:
        n = min(n, max(0, int(week_left)))
    return max(0, min(int(limit), n))


def gaps(n, seed="", median=40.0, sigma=0.85, pause_every=(4, 9), pause=(150, 600)):
    """Seconds to wait before each of n actions: log-normal (median ~40 s, a long tail), with a longer pause
    every few actions (people stop to read). Bursty like human activity, never a metronome."""
    rng = _rng("gaps", seed, n)
    out, next_pause = [], rng.randint(*pause_every)
    for i in range(n):
        g = rng.lognormvariate(math.log(median), sigma)
        if i and i == next_pause:
            g += rng.uniform(*pause)
            next_pause += rng.randint(*pause_every)
        out.append(round(min(g, 1800), 1))
    return out


def session_start(day, window="10:00-13:00"):
    """When a day's session starts: anywhere in the window, a different minute each day."""
    d = _day(day)
    lo, hi = (_hm(x) for x in window.split("-"))
    m = _rng("session", d.isoformat(), window).randint(lo, hi)
    return datetime.combine(d, time(m // 60, m % 60))


def regular(times, tolerance_min=10):
    """True when a run of times looks like a clock: every one within `tolerance_min` of the first's time of day."""
    mins = [t.hour * 60 + t.minute for t in times]
    return len(mins) >= 3 and max(mins) - min(mins) <= tolerance_min


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pace.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("post-time")
    p.add_argument("day")
    p.add_argument("--window", default="09:15-11:15")
    p.add_argument("--quarter", action="store_true", default=True)
    v = sub.add_parser("day-plan")
    v.add_argument("day")
    v.add_argument("--limit", type=int, required=True)
    v.add_argument("--week-left", type=int)
    g = sub.add_parser("gaps")
    g.add_argument("n", type=int)
    g.add_argument("--seed", default="")
    s = sub.add_parser("session")
    s.add_argument("day")
    s.add_argument("--window", default="10:00-13:00")
    a = ap.parse_args(argv)
    if a.cmd == "post-time":
        print(post_time(a.day, a.window, a.quarter).strftime("%Y-%m-%d %H:%M"))
    elif a.cmd == "day-plan":
        n = day_volume(a.day, a.limit, a.week_left)
        print(f"{n} actions", " ".join(f"{x:g}s" for x in gaps(n, a.day)))
    elif a.cmd == "gaps":
        print(" ".join(f"{x:g}" for x in gaps(a.n, a.seed)))
    else:
        print(session_start(a.day, a.window).strftime("%Y-%m-%d %H:%M"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
