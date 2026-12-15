---
name: maryada
description: The rules no writing skill, optimiser or agent may break or change - truth (every number from the story's facts), the share up front with the exact figures in the middle, privacy, and the never-list of manipulative tactics (invented numbers, fake scarcity, fake proof, engagement bait, humblebrags, borrowed authority, clickbait the post doesn't close). Use whenever text will be published under the user's name (a blog post, a LinkedIn or X post, a title, a cover, a connection note or hello), and as the gate after every writing stage. scripts/guard.py checks any text against a story's facts and the rules; other skills and tools call it, and self-improvement loops may never edit this skill.
---

# maryādā (मर्यादा): the boundary

These rules are the same for every skill and every agent, and no learning loop
may change them. Other skills say *how to write well*; this one says *what is
never written*. Its script is the gate after every stage.

## The rules

1. **Truth.** Every number a reader sees comes from the story's facts
   (`tattvabodha`): a fact's own number, a count, or a share or ratio its
   measurements prove. Nothing rounded up, nothing estimated presented as
   measured, nothing from memory. A credit goes only to what caused it.
2. **The share up front, the figures in the middle.**
   - Titles, hooks, the first lines of a post and covers lead with what the
     measurements prove ("~80% less waiting", "5x").
   - The exact before → after ("39–42 min → 7.9 min") first appears in the
     middle of the story, with how it was measured.
   - A count that *is* the hook may lead.
3. **Said right.** A time cut is "% less time" or "Nx faster", never
   "% faster" or "% slower". Never "Nx cheaper".
4. **Privacy.** No name on the story's private list, no secret, no real
   person's name or message without their consent.
5. **No manipulation.** The test: *would it still work if the reader saw
   exactly what you're doing and why?* Never:
   - invented, inflated or rounded-up numbers
   - fake scarcity or urgency ("only 3 spots", "last chance")
   - fake, bought or AI-made testimonials, followers or engagement; pods;
     automated comments or likes
   - engagement bait ("like if…", "comment YES", "follow for more",
     "tag someone", "repost if"), gated giveaways ("comment X and I'll DM it")
   - humblebrags ("humbled to…", "can't believe my tiny project…"): state
     results plainly
   - borrowed authority (logos, titles or affiliations you can't stand behind)
   - fake similarity or flattery in a message ("impressive profile!")
   - clickbait the post doesn't close ("you won't believe…", "what happened
     next…")
   - outrage bait, or anything that attacks a person or an employer
   - the same message sent to many people
6. **One story, one day.** A story's blog post and its posts go out on the
   same day and tell the same story (Kīrti enforces it).

## Using the gate

```
python3 scripts/guard.py check TEXT_FILE --story story.json --where blog|title|hook|cover|post|note
```

- `--where` says what the text is. In titles, hooks, covers and the first
  part of a post, the exact before → after figures are refused. In a blog
  post they're refused in its first quarter.
- It prints each violation and exits 1 if there is any.
- From Python: `import guard; guard.check(text, story, where)` returns
  `[(rule, message), ...]`.

## For learning loops

A loop that improves skills reads this skill's rules as fixed. It never
edits `maryada/`, never edits a test, and never sees the gate's code as
something to optimise against. A change that fails the gate is discarded,
not argued with.
