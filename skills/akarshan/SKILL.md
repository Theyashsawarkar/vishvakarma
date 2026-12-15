---
name: akarshan
description: Write the titles, hook lines and cover images that make a developer stop scrolling, for one story in every place it goes (the blog post's title and search title, its link preview, the LinkedIn post's first lines and image, the X post's first line and image), each tuned to its platform, from the story's real facts and the research on headlines and thumbnails. Use whenever titles, hooks, headlines, thumbnails, covers or OG images are needed for a blog post, a LinkedIn or X post, a launch or a README, or when asked to make a title or cover "more engaging", "catchier", "clickable" or "less technical". Covers story kinds and their frames, percentages instead of exact figures up front, the heat dial (up to playful), per-platform sizes, and scripts/hooks.py to derive the shares the facts prove, check a spec and render every platform's cover.
---

# ākarṣaṇa (आकर्षण): the pull of a good hook

One story, told in several places. Each place reads it differently, so each gets
its own title and its own picture, all telling the same true story:

| Place | What it needs | Limit |
|---|---|---|
| Blog post title (H1) | the hook, a statement | ≤ 90 characters |
| Search title (`<title>`) | the keyword first, plain | ≤ 60 |
| Search description | what the reader gets | ≤ 155 |
| Link-preview title (`og:title`) | the hook | ≤ 70 |
| LinkedIn hook | the first lines, above "…see more" on a phone | ≤ 140 |
| X hook | the first line, the whole hook | ≤ 280 weighted |
| LinkedIn image / X image | **4:5 portrait, 1080 × 1350** (fills ~70% of a phone screen) | |
| Blog cover | 16:9, 1600 × 900 | |
| Link preview (`og:image`) | 1200 × 630, the number and the headline only | |

Read `references/research.md` once: every rule here comes from it, with its
evidence. `references/frames.md` has the title frames per kind of story,
`references/numbers.md` how to say a number, and `references/covers.md` the
cover styles and sizes.

## The rules that matter most

1. **Truth first.** Every number a reader sees must come from the story's
   measured facts. Exaggerate the *language* (a metaphor, a joke, the stakes),
   never the facts. Every promise in a title is paid in the post's first
   paragraph.
2. **Percentages up front, exact figures in the middle.** Titles, hooks and
   covers lead with the share or ratio ("~80% less waiting", "5x"): it keeps the
   wow. The exact before → after ("39–42 min → 7.9 min") is the payoff in the
   middle of the post, where the reader is already reading. A count that *is*
   the hook ("236 databases") may stay; list it in `"counts"`.
3. **Say the number right.** A time cut is "% less time" or "Nx faster", never
   "% faster" (40 → 8 min is 80% less time, 5x faster, +400% speed). Under 2x:
   a share; 2–10x: "Nx" or "N% less"; past 10x or a count: the absolute.
   Round the modest way. Money: per year in the title, per month on the cover.
   `references/numbers.md` has the table.
4. **Statements beat questions.** A bare question title loses on average. A
   question works as a hook *line* with the answer in view ("Do you know what
   VITEST_WORKER_ID counts? Not workers."), never as the blog title.
5. **Pick the frame from the kind of story** (`references/frames.md`): a speed
   win, a bug hunt, a security fix, money saved, a launch, a how-to, a design
   detail, a crash mystery, a lot built in a day. Each has its own best frames,
   cover and heat.
6. **Covers show proof, not words.** A real before → after or the real
   artefact wins; words on a background lose. One focal number, a headline of
   six words or fewer, at most four short labels, every word readable at phone
   size (the smallest text 52 px on a 1080-wide image). Colour means mood:
   red broke or at risk, yellow stuck, green won, peach a gotcha, blue new.
7. **Heat 0–3.** 0 plain, 1 sharp (the default), 2 vivid (a metaphor, a
   twist), 3 playful (tabloid, meme: over the top on purpose, so it reads as
   fun). Heat 3 needs a real joke, never a real claim, and never on security or
   money stories; a meme belongs on an advice or gotcha post, never a win.
8. **Vary the look, keep the frame.** The mark, the type and where the
   headline sits stay; the layout changes, so no two posts in a row look alike.

## How to do it

1. **Read the story.** Its facts (one per line, with their numbers), its kind,
   who it's for. Save the facts to a file.
2. **Find the hook.** The most surprising true number (run
   `python3 scripts/hooks.py derive FACTS` for every share and ratio the facts
   prove), the villain (the one line, the one setting), the twist, the stakes,
   who will say "that's me".
3. **Write many, keep few.** Write 12 or more titles across the frames that suit
   the kind, at heats 0–3. Keep the best one per place, and a runner-up for the
   blog (it can be swapped later; social posts can't).
4. **Write the spec** (below) and check it:
   `python3 scripts/hooks.py check SPEC.json --facts FACTS`. Fix every error;
   read every warning and act on it unless you have a reason.
5. **Draw the covers:** `python3 scripts/hooks.py render SPEC.json --out DIR`
   writes `linkedin.png`, `x.png`, `blog.png`, `og.png` (and their `.html`)
   through headless Chromium. **Look at each one** before using it: is the
   number the first thing you see, does every word read at phone size, is
   anything cut off?
6. **In the post itself:** open with the hook, tell the story, and reveal the
   exact before → after in the middle, with how it was measured.

## The spec

```json
{
  "kind": "speed",                       // speed bug security money launch howto design crash volume
  "heat": 2,                             // 0-3
  "metric": "time",                      // "time" (a duration) or "rate" (fps, req/s): how "faster" may be said
  "counts": ["236"],                     // exact figures that are the hook itself, allowed up front
  "last_visuals": ["artefact"],          // the visuals of the last posts, newest last (to vary the look)
  "titles": {
    "blog": "…", "search": "…", "description": "…", "og": "…",
    "linkedin_hook": "…", "x_hook": "…"
  },
  "cover": {                             // shared by every platform…
    "mark": "work · CI",                 // the tool or area, top left
    "logo": "assets/logo.svg",           // optional: its logo (an image file), beside the mark
    "mood": "green",                     // red yellow green peach blue
    "number": "~80%",                    // the hero, ≤ 7 characters
    "says": "less waiting on every merge",
    "headline": "One line drowned our test database",
    "chip": "fixed: one database per worker",
    "visual": {"type": "bars", "items": [
      {"label": "before", "value": 39, "mood": "red"},
      {"label": "now", "value": 7.9, "mood": "green", "text": "−80%"}]}
  },
  "platforms": {                         // …and anything one platform needs of its own
    "x":  {"headline": "One line, 236 databases"},
    "og": {"headline": "One line made our CI ~5x slower"}
  }
}
```

A bar's `value` only sets its length; only its `text` is printed, so bars can
show the shape of a change without its exact figures.

Visuals (`references/covers.md` says which suits which kind):

- `bars`: before → after, `items` [{label, value, mood, text}]
- `artefact`: the real thing, marked up: {title, ok_until, end, break_at, ok_label, bad_label, note}
- `split`: two ways side by side: {left_tag, left, right_tag, right}
- `steps`: up to 4 numbered notes: {items: ["…"]}
- `meme`: {setup, punch} (newlines allowed)
- `receipt`: {title, items: [{label, text, gone}], total_label, total, stamp}
- `count`: {n, cols, hot: [indexes]}: the true count, drawn
- `none`: the number and the headline alone

`python3 scripts/hooks.py html SPEC.json --platform x` prints one cover's page,
to tweak or render with another tool.
