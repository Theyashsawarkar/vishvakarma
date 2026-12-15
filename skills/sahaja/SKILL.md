---
name: sahaja
description: Make automated activity on the user's own accounts look and feel like the person doing it - post times that vary day to day inside the good window instead of firing on the same minute, networking volume that varies (normal, lighter, quiet days, lighter weekends) inside the limits, irregular human gaps between actions (bursts and pauses, never a metronome), sessions that start at different times, and writing that never falls into one template. Use whenever an agent or tool posts, schedules, sends connection requests, hellos or messages, likes, follows or browses on the user's behalf (Kīrti, the mitralabha/network skill, publishing), and when planning such activity. scripts/pace.py plans the times, volumes and gaps, seeded by date so a plan is reproducible.
---

# sahaja (सहज): natural, unforced

Automation that looks automated reads as a bot to people and to platforms.
A person's activity is uneven:

- **Activity comes in bursts.** Gaps between a person's actions are
  heavy-tailed: many short ones, a few long ones (Barabási, *Nature* 2005,
  "The origin of bursts and heavy tails in human dynamics").
- **Daily volume changes.** Some days are busy, some light, some empty, and
  weekends differ.
- **Nobody acts at the same minute every day.**

Everything this skill plans is uneven in the same way, and always inside the
limits it's given.

## What to vary

- **When a post goes out:**
  - **Time:** a different time each day inside the good window (default
    09:15–11:15 local), weighted toward its middle and never repeated
    three days running.
  - **X:** its scheduler offers quarter hours, so times stay on them.
  - **Same story:** X and LinkedIn post at the same time on a story's day
    (Kīrti's one-day rule).
- **How much a day:** networking volume is drawn per day:
  - **Most days:** 70–100% of the daily limit.
  - **Some days:** a lighter 40–65%.
  - **Now and then:** a quiet day.
  - **Weekends:** lighter.
  - **Limits:** never past the daily or the weekly limit.
- **When a session starts:** a different time each day, in the user's
  usual hours.
- **Gaps between actions:** log-normal (median ~40 s, long tail) with a
  longer pause every few actions, as people stop to read. Look at
  the page before acting (scroll, read the profile) rather than acting the
  instant it loads.
- **How it's written:** no two posts follow one template; vary openings,
  shapes, lengths, whether there's a list, an emoji or a question
  (vāgmitā, "Sounding like a person"). A connection note is written for that
  person, never a mail-merge.

## The script

```
python3 scripts/pace.py post-time 2026-12-16 [--window 09:15-11:15] [--quarter]
python3 scripts/pace.py day-plan 2026-12-16 --limit 15 --week-left 60
python3 scripts/pace.py gaps 12 [--seed 2026-12-16]
python3 scripts/pace.py session 2026-12-16 [--window 10:00-13:00]
```

Every plan is seeded by the date and its kind: the same day gives the same
plan (reproducible, testable), and the next day a different one. From Python:
`post_time(day)`, `day_volume(day, limit, week_left)`, `gaps(n, seed)`,
`session_start(day)`.

## Never

- Never past a limit, to "catch up".
- Never fake activity: no likes, follows or comments for show. sahaja varies
  *when* and *how much* of real actions happen, never invents actions.
