#!/usr/bin/env python3
"""ānvīkṣikī: draw each story's choices fairly, learn from real reach slowly, and keep the odds logged.

  learn.py eligible STORY.json                      the options each factor may take for this story
  learn.py draw STORY.json [--state STATE.json] [--seed S] [--platform linkedin]
  learn.py fit OUTCOMES.json [--out STATE.json]     the weekly fit: each option's effect and the draw's new odds

Standard library only. The method follows the research in this skill's SKILL.md: uniform draws for the first
UNIFORM_FIRST posts per platform, then Thompson-style weights from a shrunk log-scale model, every option kept
between FLOOR and CAP, an option's odds moved only when it's likely best and used enough.
"""
import argparse
import hashlib
import json
import math
import random
import statistics
import sys
from datetime import date
from pathlib import Path

KINDS = ("speed", "bug", "security", "money", "launch", "howto", "design", "crash", "volume")
FRAMES = {   # the lead frames per kind (akarshan's references/frames.md)
    "speed": ("share", "how-we", "villain", "contrarian"),
    "bug": ("why", "gap", "hunt", "confession"),
    "security": ("stakes", "loss-you", "share"),
    "money": ("share", "contrarian", "loss-you"),
    "launch": ("contrast", "identity", "gap"),
    "howto": ("how-to", "identity", "list"),
    "design": ("gap", "decision", "contrast"),
    "crash": ("paradox", "why", "hunt", "tabloid"),
    "volume": ("count", "gap", "how-we"),
}
VISUALS = {   # akarshan's RECOMMENDED, the evidence-backed visuals per kind
    "speed": ("bars", "split", "none"), "money": ("receipt", "bars", "split"), "volume": ("count", "bars"),
    "bug": ("artefact", "steps", "meme"), "crash": ("artefact", "meme", "none"), "security": ("artefact", "split", "none"),
    "launch": ("split", "none", "steps"), "howto": ("steps", "split"), "design": ("split", "artefact"),
}
MAX_HEAT = {"security": 1, "money": 2, "howto": 2}
OPENINGS = ("number", "moment", "claim", "question-answered", "the-error")
FACTORS = ("frame", "heat", "visual", "opening", "question")
UNIFORM_FIRST, FLOOR, CAP = 60, 0.10, 0.60
ACT_PROB, ACT_USES = 0.80, 15
HALF_LIFE_DAYS = 120


def eligible(story):
    """{factor: [options]} this story may take: honest options only (a meme never on a win, no joke on security)."""
    kind = story.get("kind") if story.get("kind") in KINDS else "speed"
    heat = list(range(0, MAX_HEAT.get(kind, 3) + 1))
    visuals = list(VISUALS[kind])
    if kind in ("speed", "money", "launch", "security"):
        visuals = [v for v in visuals if v != "meme"]
    if not (story.get("measurements") or story.get("counts")):
        visuals = [v for v in visuals if v not in ("bars", "receipt", "count")] or ["none"]
    return {"frame": list(FRAMES[kind]), "heat": heat, "visual": visuals,
            "opening": list(OPENINGS), "question": ["yes", "no"]}


def _rng(seed):
    return random.Random(int.from_bytes(hashlib.sha256(str(seed).encode()).digest()[:8], "big"))


def _bounded(probs):
    """The nearest odds with every option between FLOOR and CAP (when there are enough options), summing to 1:
    options past a bound are pinned to it, the rest share what's left in proportion, and any share left over
    (when the bounds pin everything) goes evenly to the options still under the cap."""
    n = len(probs)
    cap = max(CAP, 1 / n)
    floor = min(FLOOR, 1 / n, (1 - cap) / (n - 1) if n > 1 else 1.0)   # bounds that can always be met
    total = sum(probs.values()) or 1.0
    p = {k: v / total for k, v in probs.items()}
    pinned = {}
    for _ in range(n + 1):
        free = {k: v for k, v in p.items() if k not in pinned}
        if not free:
            break
        left = 1.0 - sum(pinned.values())
        fsum = sum(free.values())
        scaled = {k: (v / fsum * left if fsum else left / len(free)) for k, v in free.items()}
        over = {k for k, v in scaled.items() if v > cap + 1e-12}
        under = {k for k, v in scaled.items() if v < floor - 1e-12}
        if not over and not under:
            pinned.update(scaled)
            break
        for k in over:
            pinned[k] = cap
        for k in under:
            pinned[k] = floor
    out = {k: pinned.get(k, floor) for k in p}
    rest = 1.0 - sum(out.values())
    if abs(rest) > 1e-12:
        room = [k for k in out if out[k] < cap - 1e-12] or list(out)
        for k in room:
            out[k] += rest / len(room)
    return out


def odds(factor, options, state=None, platform="linkedin"):
    """The draw's probabilities for one factor's options: uniform until the platform has UNIFORM_FIRST posts in
    the state, then the state's learnt odds (bounded), with any option the state hasn't seen at the floor."""
    st = (state or {}).get(platform) or {}
    if st.get("posts", 0) < UNIFORM_FIRST or factor not in (st.get("odds") or {}):
        return {o: 1 / len(options) for o in options}
    learnt = st["odds"][factor]
    seen = [learnt[str(o)] for o in options if str(o) in learnt]
    default = sum(seen) / len(seen) if seen else 1 / len(options)   # an unseen option: the average, never a bonus
    p = {o: learnt.get(str(o), default) for o in options}
    return _bounded(p)


def draw(story, state=None, seed=None, platform="linkedin"):
    """{factor: {"value", "p", "options"}}: each factor drawn independently among the story's eligible options,
    with the probability it was drawn with (logged: the fit needs it)."""
    seed = seed if seed is not None else f"{date.today().isoformat()}|{story.get('about', '')}"
    rng = _rng(f"draw|{seed}|{platform}")
    out = {}
    for factor, options in eligible(story).items():
        p = odds(factor, options, state, platform)
        r, acc = rng.random(), 0.0
        pick = options[-1]
        for o in options:
            acc += p[o]
            if r <= acc:
                pick = o
                break
        out[factor] = {"value": pick, "p": round(p[pick], 4), "options": options}
    return out


# ---- the weekly fit

def _weight(age_days):
    return 0.5 ** (max(0, age_days) / HALF_LIFE_DAYS)


def fit(outcomes, today=None):
    """outcomes: [{platform, day, metric, baseline, story_strength, choices: {factor: value}}]; metric is the
    primary one (earned attention per 1,000 views), baseline the platform's trailing 14-day median of it.
    Returns {platform: {"posts", "effects": {factor: {option: {mean, sd, n}}}, "odds": {factor: {option: p}}}}.
    The model, per factor: y = log1p(metric) - log1p(baseline) (growth and algorithm shifts absorbed),
    a weighted mean per option shrunk toward 0 by its own uncertainty (empirical Bayes), old data fading."""
    today = date.fromisoformat(today) if today else date.today()
    state = {}
    for platform in sorted({o["platform"] for o in outcomes}):
        rows = [o for o in outcomes if o["platform"] == platform]
        ys = []
        for o in rows:
            y = math.log1p(max(0.0, float(o["metric"]))) - math.log1p(max(0.0, float(o.get("baseline") or 0)))
            w = _weight((today - date.fromisoformat(o["day"])).days)
            ys.append((o, y, w))
        resid = [y for _, y, _ in ys]
        sigma = statistics.pstdev(resid) if len(resid) > 1 else 1.0
        sigma = max(sigma, 0.3)
        tau = 0.3                                    # prior: effects beyond ~2x are unlikely
        effects, new_odds = {}, {}
        for factor in FACTORS:
            groups = {}
            for o, y, w in ys:
                v = str((o.get("choices") or {}).get(factor))
                if v != "None":
                    groups.setdefault(v, []).append((y, w))
            eff = {}
            for v, g in groups.items():
                wsum = sum(w for _, w in g)
                mean = sum(y * w for y, w in g) / wsum if wsum else 0.0
                n_eff = wsum
                prec = n_eff / sigma ** 2 + 1 / tau ** 2   # normal-normal shrinkage toward 0
                post_mean = (n_eff / sigma ** 2) * mean / prec
                eff[v] = {"mean": round(post_mean, 4), "sd": round(1 / math.sqrt(prec), 4), "n": len(g)}
            effects[factor] = eff
            if eff:
                new_odds[factor] = _bounded(_prob_best(eff))
        state[platform] = {"posts": len(rows), "effects": effects, "odds": new_odds}
    return state


def _prob_best(eff, draws=4000, seed=7):
    """Each option's probability of being the best, by sampling its posterior; an option is moved off its
    share only when it's ACT_PROB likely best with ACT_USES uses (otherwise the odds stay even)."""
    rng = random.Random(seed)
    keys = list(eff)
    wins = dict.fromkeys(keys, 0)
    for _ in range(draws):
        best = max(keys, key=lambda k: rng.gauss(eff[k]["mean"], eff[k]["sd"]))
        wins[best] += 1
    p = {k: wins[k] / draws for k in keys}
    leader = max(p, key=p.get)
    if p[leader] < ACT_PROB or eff[leader]["n"] < ACT_USES:
        return {k: 1 / len(keys) for k in keys}       # not enough evidence: keep exploring evenly
    return p


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("eligible")
    e.add_argument("story")
    d = sub.add_parser("draw")
    d.add_argument("story")
    d.add_argument("--state")
    d.add_argument("--seed")
    d.add_argument("--platform", default="linkedin")
    f = sub.add_parser("fit")
    f.add_argument("outcomes")
    f.add_argument("--out")
    a = ap.parse_args(argv)
    if a.cmd == "eligible":
        print(json.dumps(eligible(json.loads(Path(a.story).read_text())), indent=1))
    elif a.cmd == "draw":
        state = json.loads(Path(a.state).read_text()) if a.state else None
        print(json.dumps(draw(json.loads(Path(a.story).read_text()), state, a.seed, a.platform), indent=1))
    else:
        st = fit(json.loads(Path(a.outcomes).read_text()))
        text = json.dumps(st, indent=1)
        if a.out:
            Path(a.out).write_text(text)
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
