# Frames: how to tell it, by kind of story

## The frames

| Frame | Shape | Works because | Watch out |
|---|---|---|---|
| The gap | "One line in our setup made 236 databases" | says what happened, keeps the how (Loewenstein's gap) | never withhold so much it's a riddle ("you won't believe…") |
| The share | "~80% less waiting on every merge" | concrete, big, measured | the exact figures go in the post |
| How we | "How we cut merge time by ~80%" | promises a method | best as the search title; in a feed, lead with the result |
| Why | "Why half our CI runs failed" | promises the cause, the best payoff in a bug story | weak when the reason is obvious |
| When to | "When should a test file get its own database?" | promises judgment, ages well | pair it with a number |
| The confession | "We made 236 databases by accident" | a person, a mistake, a fix | only what the facts say ("for months" needs a fact) |
| Loss + you | "Your test setup may be making databases it never drops" | a loss the reader may be taking now | "may", not fear ("ticking time bomb" loses) |
| The contrarian | "Our tests weren't slow. Their database was drowning." | breaks the reader's assumption | the post must prove it |
| Identity | "Running Vitest with MongoDB? Check this line." | the right readers say "that's me" | "you" as filler loses |
| The hunt | "Our CI kept dying at minute 12" | a mystery to close | it's curiosity, not "open loops in memory" (that's a myth) |
| Stakes | "When the test DB died, CI failed for 70 more minutes" | the cost, felt | keep it true |
| The quiz | "Spot the bug: test-worker-${VITEST_WORKER_ID}" | the reader tries; answers become comments | X/LinkedIn only, never a blog title or cover |
| The list | "3 changes that made CI ~5x faster" | the size of the meal up front | the real count, never padded |
| The metaphor | "Our CI was quietly building a database graveyard" | vivid, remembered | heat 2–3 |
| The tabloid | "236 databases. One mongod. No survivors." | so over the top it reads as fun | heat 3, one post in ten at most |

## By kind of story

| Kind | Lead frames | Cover visual | Mood | Heat | Never |
|---|---|---|---|---|---|
| speed (a win) | the share · how we · the villain | bars · split · none | green | 1–2 | "blazing fast" |
| bug (a hunt) | why · the gap · the hunt | artefact · steps · meme | peach | 1–3 | the cause in the title |
| security | stakes · loss + you · the share | artefact · split · none (red) | red | 0–1 | jokes, memes, tabloid |
| money | the share (a year) · contrarian | receipt · bars | green | 1–2 | a saving without its before |
| launch | contrast with the old way | split · none | blue | 1–2 | "excited to announce" |
| howto | how to (search) · identity · list | steps · split | green | 0–1 | the same recipe twice |
| design | the gap · a decision | split · artefact | peach | 1–2 | a screenshot you must zoom into |
| crash (a mystery) | paradox · absurdity · why | artefact · meme | red | 2–3 | hiding that it's fixed |
| volume (built a lot) | the count + the gap | count · bars | green | 1–2 | claiming more than shipped |

## Per platform

- **Blog H1:** the best hook as a statement, at heat 1–2.
- **Search title:** the keyword first ("Vitest + MongoDB: …"), plain, ≤ 60 characters.
- **LinkedIn hook:** the hook and the stakes in ≤ 140 characters (the phone's fold); one emoji to open is fine.
- **X hook:** the hook in the first line; heat can run a step hotter than LinkedIn.
- **og:title:** the hook, ≤ 70; X shows only the image on link cards, so the og image carries the headline.

## The heat dial

| Heat | Example | Use |
|---|---|---|
| 0 plain | "Fixing test-database churn in a Vitest CI" | docs, changelogs, search titles |
| 1 sharp | "One line in our test setup made 236 databases" | the default |
| 2 vivid | "Our tests weren't slow. Their database was drowning." | a real surprise in the story |
| 3 playful | "236 databases. One mongod. No survivors." | fun stories; never security or money |
