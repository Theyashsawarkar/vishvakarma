---
name: kirti
description: Hand finished work to Kīrti, the tool that turns the user's real achievements into blog posts, LinkedIn and X posts and résumé notes - `kirti idea` for a story (a measurable improvement, a hard bug found, a feature or tool shipped, a migration), `kirti win` for a smaller one-liner, `kirti revise` when the user wants a post or blog post changed, `kirti show/blog/skip`. Use before ending any task that produced something worth telling (without being asked, if the user's instructions say so), and whenever the user asks to change, check, skip or see a post, blog post or story.
---

# Kīrti: wins become stories

*Kīrti* (कीर्ति) is renown, the good name that work earns. Kīrti is the only
way the user's achievements reach their blog, LinkedIn and X, and their
résumé notes. You hand it the facts; it writes, checks and schedules.

## Hand over a story

When you finish something worth telling (a measurable improvement, a hard
bug found, a feature or tool shipped, a migration done):

```sh
kirti idea $'<title>\n<what happened, before -> after numbers>' --file <report or notes> --image <clean picture>
```

- The files are copied privately; write a short notes `.md` if there's no report.
- An image, if any, must be clean: no names, IDs or URLs.
- **Real numbers only**: ones you measured or read. Never guess a metric.
- Tell the user what you handed over (the idea's number).

A smaller achievement that isn't a story:

```sh
kirti win '<one line>' --metric '<before -> after>' --tag <Skill> --day <YYYY-MM-DD>
```

Work stories may name the employer, a client or a repo inside the files:
Kīrti keeps them private and holds any public text that names them. Never put
a secret (key, token) in a brief.

## Never post yourself

Kīrti writes the blog post first, then the posts, and schedules them. The
user has approved everything ahead; **their power is the veto**: each post's
notice comes 12 hours before it goes out, and they skip it
(`kirti skip <id>`) if it mustn't go online. Never ask them to approve, and
never leave posts waiting as drafts for them.

## Changing a post

When the user asks for a change ("make the hook sharper", "drop the second
paragraph", "fix the number in the blog"):

```sh
kirti revise <post id> '<what to change>'      # --blog to change the blog post too
```

Kīrti rewrites only that, from the story's own files and facts, checks it
again and keeps its slot; a skipped or held post is scheduled again.
`kirti show <id>` and `kirti blog <id>` show the story.

## The rules Kīrti enforces (never work around them)

- **One story, three places, one day:** the blog post plus the X and
  LinkedIn posts linking it, all telling the same story (the posts are the
  blog cut short). The blog page is up at its fixed URL once scheduled and
  listed from 00:05 that day; X and LinkedIn post at the same time that day
  (10:00 IST by default). A story with no blog post gets no slot; moving one
  version moves the story.
- **Its own titles and pictures for each place** (through the `akarshan`
  skill, which you also use for any title, hook, thumbnail or cover
  anywhere): a 4:5 picture each for LinkedIn and X, a 16:9 blog cover, a
  1200 × 630 link preview; a search title and description, a preview title,
  LinkedIn's first 140 characters and X's first line. Percentages up front,
  exact figures in the middle ("~80% less waiting", never "80% faster" for a
  time cut). Proof, not words: a real before → after or the real thing
  marked up; colour is the mood (red broke, yellow stuck, green a win, peach
  a gotcha); readable at phone size. No code, raw screenshots, placeholders,
  bare logos or blurred gradients. Every number is in the story's facts.
  No cover, no slot.
- **It runs in the cloud:** `kirti sync` puts each scheduled story on the
  sites' own schedulers, so it goes out with the laptop off. A post in a
  site's queue is changed or cancelled there, never by Kīrti's timers too.
