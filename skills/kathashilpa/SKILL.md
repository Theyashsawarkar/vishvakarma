---
name: kathashilpa
description: Write the long form of a story - the blog post - in the author's own voice, from the story's checked facts (tattvabodha's story.json) - start inside the problem, put the result's share in the first lines, tell the hunt and an honest dead end, reveal the exact before -> after figures in the middle with how they were measured, give the reusable code or checklist away, end with the one lesson. Use whenever a blog post, write-up, case study, postmortem, devlog or long-form story about real work is wanted (Kīrti runs it after the facts stage), or to rewrite one in the author's voice. scripts/blog.py checks the result (shape, length, every number against the facts, the reveal in the middle, maryada's rules).
---

# kathāśilpa (कथाशिल्प): the craft of the story

The blog post is the whole story. The LinkedIn and X posts are cut from it
(sūkti), and its title and covers come from ākarṣaṇa. It may say only what
the facts say (tattvabodha), never anything maryādā forbids, and it uses
vāgmitā's evidence where it helps.

## Input

- `story.json` from tattvabodha (facts, measurements, counts, hook assets,
  kind, audience)
- the author's voice file, if given (it wins over the defaults below)
- the blog's categories and series (key: what it's about)
- the draw for this story (frame, heat) when a learning loop chose it:
  write in that frame, at that heat
- the blog post's link template, the tool's own link (if any)

## Output: blog.json

```json
{"title": "the hook as a statement, under 90 characters",
 "summary": "one line under the title and on its card, under 200 characters",
 "category": "one of the blog's categories",
 "series": "",
 "body": "Markdown, no title line, '## ' sections"}
```

## The shape (a true story, told well)

1. **The opening (first lines):** put the reader inside the problem, and
   give the result as its share or ratio ("~80% less waiting", "5x") so the
   curiosity gap closes early. No exact before → after yet.
2. **What was wrong:** what was seen, the number that looked off (as a
   share or a feeling of the cost, not the exact figures).
3. **The hunt:** what was tried, including **one honest dead end**: what
   didn't work and why it looked right.
4. **The cause:** the real reason, with the code, config or log that shows
   it (short, the part that matters).
5. **The fix and the reveal (the middle):** what changed, then the exact
   before → after with how it was measured ("39–42 min → 7.9 min, real
   merges on 9 and 10 Dec, queue time not counted"). This is where the
   precise numbers earn trust: the reader is already in the story.
6. **Something to take away:** the reusable thing, given freely (the
   script, the config, the checklist), and the one lesson, said plainly.
7. **Optional:** one specific question the author will really answer.

Vary the shape across posts; don't force all seven every time.

## Voice (defaults; the author's voice file wins)

- **Plain and personal.** An engineer telling a friend what happened:
  first person, plain words, short and long sentences mixed, contractions
  fine.
- **No hype, no stock phrases.** No "excited to announce", "game-changer",
  "let's dive in", "in today's fast-paced world".
- **Concrete details only someone who did the work would know:** the
  error text, the odd timestamp, the wrong first guess.
- **Results stated plainly:** no humblebrag, no false modesty.
- **Credit and privacy:** credit what caused what; never name an employer,
  client, colleague or anything on the story's private list.

## Length and form

- **Length:** 500–1500 words.
- **Structure:** no `# ` title line (the title shows above); `## `
  sections; code blocks where they matter.
- **Title:** a statement, not a question; the hook; at most 90 characters.
- **Summary:** what the reader gets, at most 200 characters.

## Check it

`python3 scripts/blog.py check blog.json --story story.json` checks:

- the shape and length;
- every number against the facts;
- titles and the first quarter free of exact figures, and the figures
  revealed later;
- maryādā's never-list.

Fix every error.
