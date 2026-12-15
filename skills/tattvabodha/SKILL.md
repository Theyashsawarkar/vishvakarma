---
name: tattvabodha
description: Find a story's facts before anyone writes a word of it - every claim with the file, commit or note it comes from, every before -> after measured result as structured numbers, the counts worth telling, what is guessed, what must stay private, the kind of story and how strong it is. Use as the first stage of writing any blog post, social post, launch note or résumé line about work that was done (Kīrti runs it before every story), or whenever asked to pull the facts, numbers or achievements out of a repo, a report, notes or a conversation. scripts/facts.py checks the result and derives the shares (~80% less time) and ratios (5x) the measurements prove, which every later stage may use.
---

# tattvabodha (तत्त्वबोध): knowing what is true

Everything written later (the blog post, the posts, the titles, the cover)
may say only what this stage found. Get it right here and nothing downstream
has to guess.

## What to produce: story.json

```json
{
  "kind": "speed",                 // speed bug security money launch howto design crash volume
  "about": "one line: what happened",
  "audience": ["backend engineers", "engineering managers"],
  "facts": [
    {"id": "f1", "claim": "Merge to live on development took 39–42 min before and 7.9 min after",
     "source": "ci-before-vs-now-10Dec.txt"}
  ],
  "measurements": [
    {"id": "m1", "what": "merge to live", "before": [39, 42], "after": [7.9], "unit": "min",
     "better": "lower", "metric": "time", "fact": "f1", "how": "real merges, 9 vs 10 Dec, queue time not counted"}
  ],
  "counts": [{"what": "test databases made per run", "value": 236, "fact": "f3"}],
  "hook_assets": {"villain": "one line in the test setup", "twist": "the tests weren't slow; their database was",
                  "stakes": "every failed run cost 60–81 minutes", "lesson": "name test databases by worker slot"},
  "strength": {"novelty": 4, "stakes": 4, "proof": 5, "breadth": 3},
  "guesses": ["claims about the author's own reasons or feelings the sources don't show"],
  "private": ["names that must never appear in public text: employer, client, colleagues, hosts"]
}
```

- **facts:** every claim anyone may make, each one sentence, each with its
  `source`: a file path, a commit, a section of a note. No source, no fact.
- **measurements:** every result that was measured before and after.
  - `before` and `after` are lists: one value, or a range as [low, high].
  - `better` is "lower" or "higher".
  - `metric` says what was measured: "time" (a duration), "rate" (fps, req/s), "cost", "size", "count" or "share".
  - `how` says how it was measured. Only measured numbers belong here;
    estimates and targets go in facts as "planned"/"estimated" or nowhere.
  - **Results only, not settings.** A measurement is an outcome that was
    measured: time, cost, speed, errors, reach, size of an output. A setting
    or spec that was *changed* is not one: an instance going from 8 GB to
    4 GB, a timeout from 30 s to 10 s, a pool of 5 workers. Those are facts,
    and their numbers may be said anywhere; only results are told as a share
    up front and revealed in the middle.
- **counts:** a number that is a story by itself (236 databases, 40 games),
  not a before → after.
- **strength:** rate 1–5 *before* anything is written (this is how the
  learning loop later tells a strong story from a strong headline):
  - **novelty:** would a developer learn something new?
  - **stakes:** what it cost, or what it could have cost
  - **proof:** how measured it is
  - **breadth:** how many developers this applies to
- **guesses:** anything about the author's own experience, reasons or
  feelings that the sources don't show. A story with guesses is held until
  someone confirms them.
- **private:** every name that must never be published.

## How

1. Read every source given (the repo's README, CHANGELOG, commits and
   diffs; the brief's files; the notes). Never invent a source.
2. Write the facts as plain sentences, one claim each.
3. Pull every measured before → after into `measurements` with its unit,
   direction and how it was measured. A range stays a range.
4. Check it: `python3 scripts/facts.py check story.json --root SOURCES_DIR`.
   Fix every error.
5. `python3 scripts/facts.py shares story.json` prints what the
   measurements prove, said the right way ("~80% less time", "5x faster",
   never "80% faster"). Later stages use only these, the counts, and the
   facts' own numbers.

## Rules

- **Measured or nothing.** No rounding up, no "about" that wasn't in the
  source, no number from memory. A range is quoted as its range.
- **Credit only what caused it.** If two changes made something faster, say so.
- **Private stays private.** List the names; later stages refuse text that
  contains them.
