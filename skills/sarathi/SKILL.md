---
name: sarathi
description: Work with Sārathi, the user's life system (tools mcp__sarathi__*, named sarathi_*) - who they want to become (visions, goals), the plan and each day's karma, feedback and evening reviews, deviations and the patterns learnt from them, money (budget, expenses), food and body numbers, gym sessions and programmes, style (wardrobe, outfits, skin care), books and highlights, skills and learning paths, calendar, predictions, the weekly and monthly letters, and Saṃvāda (the chat with Sārathi). Read this before the first sarathi call, and whenever the user talks about their day, plan, habits, goals, spending, food, workouts, clothes, reading or how they're doing. Covers starting with sarathi_context, which tool records what, what costs a model call, and what never to do.
---

# Sārathi: the user's life system

Sārathi (the charioteer) keeps the user's facts, plan and days, and coaches
them in Saṃvāda, the chat on their phone and dashboard. Its tools read and
write that store: what you save becomes what Sārathi believes about the
user, so save only what the user said or the data shows.

## Always first

`sarathi_context`: the user, their facts, visions, goals, the current plan,
the last 14 days, open deviations, money and level. Don't plan, advise or
record from memory before reading it.

## Which tool

| The user says / you need | Tool |
|---|---|
| A fact about them ("I'm vegetarian", "I wake at 6") | `sarathi_learn` (one per area+key; a new value replaces the old) |
| Name, timezone, wake/sleep settings | `sarathi_user_update` |
| Who they want to be / a goal | `sarathi_vision_set`, `sarathi_goal_add`, `sarathi_goal_update` |
| Today's or a day's plan | `sarathi_day`; add one: `sarathi_karma_add` |
| Did it / skipped it / moved it | `sarathi_karma_done` (effort, mood 1–5, note), `sarathi_karma_skip` (reason, becomes a deviation), `sarathi_karma_move` |
| Why the day went off plan | `sarathi_deviation_answer` |
| Evening review | `sarathi_review` |
| A new plan | `sarathi_plan_commit` (your plan, with why it changed) or `sarathi_plan_build` (Sārathi's planner; a model call) |
| Money | `sarathi_expense_add` (rupees), `sarathi_budget_set`, `sarathi_money` |
| Food, body | `sarathi_food`, `sarathi_body_set` |
| Gym | `sarathi_gym_today`, `sarathi_gym_log_set`, `sarathi_gym_finish`, `sarathi_gym_exercises`; a new programme: `sarathi_gym_build_programme` (ask about injuries first) |
| Style | `sarathi_style_status`, `sarathi_outfit`, `sarathi_wardrobe(_add)`, `sarathi_product_add`, `sarathi_shopping_add` |
| Books | `sarathi_books`, `sarathi_highlights`, `sarathi_books_sync` (from Vāgdevī on the phone) |
| Skills and learning | `sarathi_skills`, `sarathi_skill_evidence`, `sarathi_learning_paths`, `sarathi_learning_path_add` |
| Calendar | `sarathi_calendar_events`, `sarathi_calendar_sync` |
| "What did I say about…" | `sarathi_memory_search`; the chat itself: `sarathi_messages` |
| What the watchers saw (music, agents, screen time) | `sarathi_sakshi_summary`, `sarathi_events` |
| Letters, reviews of the week/month | `sarathi_letters`; write one now: `sarathi_review_week`, `sarathi_letter_month` |
| A verse | `sarathi_verse_search` (only verified text from its library) |

## Rules

- **Record what is true**: mark karma done only when the user did it; never
  invent feedback, moods, numbers or facts. When unsure, ask (dvarapala's
  `ask_user`) or leave it.
- **`sarathi_say` posts as Sārathi** into the user's chat. Use it only when
  the user asked you to leave Sārathi a message there; it is not how you ask
  the user something.
- **Some tools call a model and cost money**: `sarathi_plan_build`,
  `sarathi_gym_build_programme`, `sarathi_kundali_rebuild`,
  `sarathi_patterns_extract`, `sarathi_review_week`, `sarathi_letter_month`,
  `sarathi_appearance_analyse`, `sarathi_darsana` (imagined pictures, always
  labelled imagined). Call them when the user asked for that result, not to
  explore.
- **Verses are never written or adapted**: quote only what
  `sarathi_verse_search` returns, with its source.
- **Photos stay private**: `sarathi_photo_add` keeps them in Sārathi's store
  for its own models; never send them elsewhere.
- Money is in rupees when you write it; `sarathi_money` answers in paise.
