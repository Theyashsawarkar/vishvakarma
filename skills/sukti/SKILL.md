---
name: sukti
description: Cut a story into its LinkedIn post and its X post, each made for its platform and its readers - the hook and the stakes before LinkedIn's "see more" fold (~140 characters on a phone), the sharpest true detail in X's first line, the share up front and exact figures only after it, results stated plainly, at most one specific question the author will answer, the blog link, no engagement bait, and never the same template twice. Use whenever a LinkedIn post, an X post or thread, or any short social post is wanted about real work (Kīrti runs it beside akarshan after the blog post is written), or to sharpen one. scripts/posts.py checks both (lengths, the fold, the link, every number against the facts, maryada's rules, variety against recent posts).
---

# sūkti (सूक्ति): the well-said line

The posts are the blog post cut short, for people scrolling. Each platform
reads differently, so each gets its own text. Facts from tattvabodha, rules
from maryādā, tactics from vāgmitā, titles from ākarṣaṇa (the posts' hooks
tell the same share as the titles).

## Input

- **The story:** `story.json` (tattvabodha).
- **The blog post:** `blog.json` (kathāśilpa).
- **The hooks:** the story's hooks (ākarṣaṇa's titles).
- **The blog post's link.**
- **The draw:** this story's frame, heat and the question-or-not draw.
- **Recent openings:** the first lines of the last few posts, to vary from.
- **The voice:** the author's voice file (it wins over the defaults).

## Output: posts.json

```json
{"linkedin": "the LinkedIn post", "x": "the X post"}
```

## LinkedIn

- **The first ~140 characters:** the hook and the stakes, stated plainly.
  They carry the share or the count, never the exact before → after.
- **Then the story, cut short:**
  - the cause;
  - the turn;
  - one concrete detail only the author would know;
  - why it matters, in a few short lines;
  - the exact figures after the hook, if they help.
- **At most one specific question** the author will really answer
  (optional; the draw says).
- **The blog link** on its own line.
- **Hashtags:** 0–3, only if they're real topics. Never tag people for reach.
- **Length:** up to ~1,300 characters reads well.

## X

- **First line:** the sharpest true detail, with the share or the count.
- **Then:** a line of the story, or a debatable true claim, or a real
  question.
- **The blog link:** last; it counts 23 characters.
- **Limit:** 280 weighted characters (an emoji counts 2). At most one
  hashtag.

## Sound like a person

- **Vary the openings, shapes and lengths:** don't open like the recent
  posts.
- **Emoji:** at most one to open, if the voice uses them.
- **No stock phrases**, no humblebrag, no hype.
- **Never ask for likes, follows, reposts or keyword comments** (LinkedIn
  demotes it, X's readers punish it).

## Check it

`python3 scripts/posts.py check posts.json --story story.json --link URL [--recent recent.txt]`
checks:

- lengths and the LinkedIn fold;
- the link;
- every number against the facts, and no exact figures before the fold;
- maryādā's never-list;
- question and hashtag counts;
- an opening too close to a recent one.

Fix every error.
