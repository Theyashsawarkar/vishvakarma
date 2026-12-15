#!/usr/bin/env python3
"""tattvabodha: check a story's facts and derive what its measurements prove.

  facts.py check STORY.json [--root DIR]   what's wrong with it (exit 1 on errors)
  facts.py shares STORY.json               the shares and ratios its measurements prove, said the right way
  facts.py allowed STORY.json              every number later stages may print (one per line)

Standard library only. Imported by other skills and tools (`check`, `shares`, `allowed_numbers`).
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

KINDS = ("speed", "bug", "security", "money", "launch", "howto", "design", "crash", "volume")
METRICS = ("time", "rate", "cost", "size", "count", "share")
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def norm(n):
    n = str(n).replace(",", "")
    return n.rstrip("0").rstrip(".") if "." in n else n


def _nums(xs):
    return isinstance(xs, list) and 1 <= len(xs) <= 2 and all(isinstance(x, (int, float)) and x >= 0 for x in xs)


def check(story, root=None):
    """(errors, warnings) for a story.json."""
    err, warn = [], []
    if not isinstance(story, dict):
        return ["story.json must be an object"], []
    if story.get("kind") not in KINDS:
        err.append(f"kind must be one of {', '.join(KINDS)}")
    facts = story.get("facts")
    for k in ("measurements", "counts"):
        if story.get(k) is not None and not isinstance(story.get(k), list):
            err.append(f"{k} must be a list")
            story = {**story, k: []}
    if not isinstance(facts, list) or not facts:
        err.append("facts: at least one, each {id, claim, source}")
        facts = []
    ids = set()
    for i, f in enumerate(facts):
        if not isinstance(f, dict) or not str(f.get("claim", "")).strip():
            err.append(f"facts[{i}] has no claim")
            continue
        if not str(f.get("source", "")).strip():
            err.append(f"facts[{i}] ({f.get('id')}) has no source: no source, no fact")
        elif root:
            src = str(f["source"]).split(";")[0].split(" (")[0].strip()
            if "/" in src or "." in src:
                p = (Path(root) / src).resolve()
                if Path(root).resolve() not in p.parents and p != Path(root).resolve():
                    err.append(f"facts[{i}]: source {src!r} is outside the sources")
                elif not p.exists() and not re.fullmatch(r"[0-9a-f]{7,40}", src):
                    warn.append(f"facts[{i}]: source {src!r} isn't a file in the sources (a commit or a section is fine)")
        if not isinstance(f.get("id"), str) or not f["id"].strip():
            err.append(f"facts[{i}]: its id must be a string")
            continue
        if f["id"] in ids:
            err.append(f"facts: id {f['id']!r} twice")
        ids.add(f["id"])
    for i, m in enumerate(story.get("measurements") or []):
        where = f"measurements[{i}] ({m.get('what', '?')})" if isinstance(m, dict) else f"measurements[{i}]"
        if not isinstance(m, dict):
            err.append(f"{where} must be an object")
            continue
        if not (_nums(m.get("before")) and _nums(m.get("after"))):
            err.append(f"{where}: before and after must be [n] or [low, high]")
            continue
        if m.get("better") not in ("lower", "higher"):
            err.append(f"{where}: better must be 'lower' or 'higher'")
        if m.get("metric") not in METRICS:
            err.append(f"{where}: metric must be one of {', '.join(METRICS)}")
        if not isinstance(m.get("fact"), str) or m.get("fact") not in ids:
            err.append(f"{where}: its fact {m.get('fact')!r} isn't in facts")
        else:
            claim = next(f["claim"] for f in facts if isinstance(f, dict) and f.get("id") == m["fact"])
            said = _claim_numbers(claim)
            for v in [*m["before"], *m["after"]]:
                if norm(v) not in said:
                    err.append(f"{where}: {v:g} isn't in its fact's claim ({m['fact']})")
        if not str(m.get("how", "")).strip():
            warn.append(f"{where}: say how it was measured")
    for i, c in enumerate(story.get("counts") or []):
        if (not isinstance(c, dict) or not isinstance(c.get("value"), (int, float)) or not isinstance(c.get("fact"), str)
                or c.get("fact") not in ids):
            err.append(f"counts[{i}]: needs {{what, value, fact}} with a fact from facts")
            continue
        claim = next(f["claim"] for f in facts if isinstance(f, dict) and f.get("id") == c["fact"])
        if norm(c["value"]) not in _claim_numbers(claim):
            err.append(f"counts[{i}] ({c.get('what', '?')}): {c['value']:g} isn't in its fact's claim ({c['fact']})")
    s = story.get("strength") if isinstance(story.get("strength"), dict) else {}
    for k in ("novelty", "stakes", "proof", "breadth"):
        if not isinstance(s.get(k), int) or not 1 <= s[k] <= 5:
            err.append(f"strength.{k} must be 1-5")
    for k in ("guesses", "private"):
        if not isinstance(story.get(k, []), list):
            err.append(f"{k} must be a list")
    return err, warn


def _round_down(x, step):
    return math.floor(x / step + 1e-9) * step


def shares(story):
    """What each measurement proves, read modestly (the before's end nearer the after; the after's end
    nearer the before), said the right way for its metric. [{measurement, share, ratio, say: [...]}]."""
    out = []
    for m in story.get("measurements") or []:
        if not isinstance(m, dict) or not _nums(m.get("before")) or not _nums(m.get("after")):
            continue
        b, a = m["before"], m["after"]
        if m.get("better") == "lower":
            old, new = min(b), max(a)          # the smallest drop the numbers allow
            if new <= 0 or old <= new:
                continue
            pct = (old - new) / old * 100
            ratio = old / new
        else:
            old, new = max(b), min(a)
            if old <= 0 or new <= old:
                continue
            pct = (new - old) / old * 100
            ratio = new / old
        share = round(pct)                    # 79.7% reads as ~80%
        ratio_s = f"{math.floor(ratio * 10 + 1e-9) / 10:g}" if ratio < 10 else str(math.floor(ratio))
        metric = m.get("metric")
        if m.get("better") == "lower":
            say = {"time": [f"~{share}% less time", f"{ratio_s}x faster" if ratio >= 1.95 else f"{share}% faster to finish"],
                   "cost": [f"{share}% less", f"~{share}% cheaper"],
                   "size": [f"{ratio_s}x smaller" if ratio >= 2 else f"{share}% smaller", f"{share}% smaller"],
                   }.get(metric, [f"{share}% lower", f"{ratio_s}x lower"])
        else:
            say = {"rate": [f"{ratio_s}x the {m.get('what', 'rate')}" if ratio >= 2 else f"+{share}% {m.get('what', '')}".strip()],
                   }.get(metric, [f"+{share}%", f"{ratio_s}x"])
        if metric == "time" and m.get("better") == "lower" and ratio < 1.95:
            say = [f"~{share}% less time"]
        out.append({"measurement": m.get("id"), "what": m.get("what"), "share": share,
                    "share_floor5": int(_round_down(pct, 5)), "ratio": ratio_s,
                    "difference": f"{old - new:g}" if m.get("better") == "lower" else f"{new - old:g}",
                    "unit": m.get("unit", ""), "say": say,
                    "never": ["% faster" if metric == "time" else None, "x cheaper" if metric == "cost" else None]})
        out[-1]["never"] = [x for x in out[-1]["never"] if x]
    return out


WORDS = {w: str(i) for i, w in enumerate(["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
                                           "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
                                           "seventeen", "eighteen", "nineteen", "twenty"])}

ADVERBS = {"once": "1", "twice": "2", "thrice": "3"}      # "it woke the player once" says 1


def _claim_numbers(text):
    """The numbers a claim says, in digits or in words ("three changes" says 3)."""
    text = str(text)
    out = {norm(n) for n in NUM.findall(text)}
    out |= {d for w, d in {**WORDS, **ADVERBS}.items() if re.search(rf"\b{w}\b", text, re.I)}
    return out


def allowed_numbers(story):
    """Every number a later stage may print: the facts' own numbers (digits or words), the counts, and what the
    measurements prove."""
    out = set()
    for f in story.get("facts") or []:
        if isinstance(f, dict):
            out |= _claim_numbers(str(f.get("claim", "")))
    for c in story.get("counts") or []:
        if isinstance(c, dict) and isinstance(c.get("value"), (int, float)):
            out.add(norm(c["value"]))
    for s in shares(story):
        out |= {str(s["share"]), str(s["share_floor5"]), norm(s["ratio"]), norm(s["difference"])}
    return out


def measured(story):
    """The before -> after figures themselves: what titles and covers say as a share, not as the figure."""
    out = set()
    for m in story.get("measurements") or []:
        if isinstance(m, dict):
            out |= {norm(v) for v in [*(m.get("before") or []), *(m.get("after") or [])] if isinstance(v, (int, float))}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="facts.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("story")
    c.add_argument("--root")
    for name in ("shares", "allowed"):
        sub.add_parser(name).add_argument("story")
    a = ap.parse_args(argv)
    story = json.loads(Path(a.story).read_text())
    if a.cmd == "check":
        err, warn = check(story, a.root)
        for e in err:
            print(f"error: {e}")
        for w in warn:
            print(f"warning: {w}")
        print("ok" if not err else f"{len(err)} error(s)")
        return 1 if err else 0
    if a.cmd == "shares":
        for s in shares(story):
            print(f"{s['what']}: {' · '.join(s['say'])}   (never: {', '.join(s['never']) or '-'})")
        return 0
    for n in sorted(allowed_numbers(story), key=float):
        print(n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
