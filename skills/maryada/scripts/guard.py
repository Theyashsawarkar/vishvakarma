#!/usr/bin/env python3
"""maryādā's gate: what a text must never say, checked against the story's facts.

  guard.py check TEXT_FILE --story STORY.json --where blog|title|hook|cover|post|note [--private FILE]

From Python: check(text, story, where, private=()) -> [(rule, message)]. Standard library only.
The numbers come from tattvabodha's facts.py (the sibling skill), imported from beside this one.
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WHERES = ("blog", "title", "hook", "cover", "post", "note")
UP_FRONT = ("title", "hook", "cover")            # the whole text is "before the story"
NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")


def _facts():
    """tattvabodha's facts.py: the one place numbers are derived."""
    for d in (HERE.parent.parent / "tattvabodha" / "scripts",):
        f = d / "facts.py"
        if f.is_file():
            spec = importlib.util.spec_from_file_location("tattvabodha_facts", f)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise SystemExit("maryada needs the tattvabodha skill beside it")


FACTS = _facts()

# (rule, pattern, message). Case-insensitive. Written for what a reader would recognise as the tactic.
NEVER = [
    ("bait", r"\b(like|repost|share|retweet)\s+(this\s+)?if\b", "asks for likes or reposts (engagement bait)"),
    ("bait", r"\b(?i:comment)\s+[\"'“]?(?-i:[A-Z0-9]{2,})[\"'”]?(?!\w)", "asks for a keyword comment (engagement bait)"),
    ("bait", r"\b(follow|subscribe)\s+(me\s+)?for\s+more\b", "asks for follows (engagement bait)"),
    ("bait", r"\btag\s+(a|someone|your|3|three|two)\b", "asks readers to tag people (engagement bait)"),
    ("bait", r"\b(drop|leave)\s+a\s+[\"'“]?\w+[\"'”]?\s+(below|in the comments)\b", "asks for a token comment (engagement bait)"),
    ("gated", r"\b(dm|message)\s+me\s+[\"'“]\w+", "gates the content behind a DM keyword"),
    ("gated", r"\bcomment\b.{0,40}\b(and|&)\s+i'?ll\s+(dm|send)\b", "gates the content behind a comment"),
    ("scarcity", r"\bonly\s+\d+\s+(spots?|seats?|places?|left)\b", "fake scarcity"),
    ("scarcity", r"\b(last chance|limited time|act now|hurry|before it'?s gone|ends tonight)\b", "fake urgency"),
    ("humblebrag", r"\b(humbled|honou?red)\s+(and\s+\w+\s+)?to\b", "humblebrag: state the result plainly"),
    ("humblebrag", r"\bcan'?t\s+believe\s+(my|our|this)\s+(little|tiny|small|silly)\b", "humblebrag: state the result plainly"),
    ("humblebrag", r"\b(so\s+)?blessed\s+to\b", "humblebrag: state the result plainly"),
    ("clickbait", r"\byou\s+won'?t\s+believe\b|\bwhat\s+happened\s+next\b|\bthis\s+one\s+(weird\s+)?trick\b|\bshocking\b",
     "clickbait the text doesn't close"),
    ("flattery", r"\b(impressive|amazing|great|awesome)\s+profile\b|\bi\s+came\s+across\s+your\s+profile\b",
     "generic flattery (say the one specific, rare thing you share)"),
    ("authority", r"\b(10x|rockstar|ninja|guru|thought leader)\b", "borrowed or inflated authority"),
]
WRONG_SPEED = re.compile(r"\d+(?:\.\d+)?\s*%\s*(faster|quicker|slower)", re.I)
TIMES_WORD = re.compile(r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty)\s+times\s+"
                        r"(?=(faster|slower|more|less|fewer|as|the|bigger|smaller|cheaper|quicker|higher|lower)\b)", re.I)
CODE = re.compile(r"```.*?(?:```|\Z)|`[^`\n]*`", re.S)
LIST_MARK = re.compile(r"(?m)^[ \t]*(?:[-*+][ \t]+)?\d{1,2}[.)][ \t]")
HEX = re.compile(r"[0-9a-f]{7,40}")


def _prose(text):
    """The text with code (fenced blocks, `inline`) blanked out, same length: numbers in code aren't claims."""
    return CODE.sub(lambda m: " " * len(m.group()), text)


CHEAPER_X = re.compile(r"\d+(?:\.\d+)?\s*[x×]\s*cheaper|\b\w+\s+times\s+(cheaper|less)\b", re.I)


def _norm(n):
    return FACTS.norm(n)


def check(text, story, where, private=(), metric_rate=False):
    """[(rule, message)] for everything in text that breaks maryādā, against the story's facts."""
    if where not in WHERES:
        raise ValueError(f"where must be one of {', '.join(WHERES)}")
    out = []
    allowed = FACTS.allowed_numbers(story)
    proven = {str(s["share"]) for s in FACTS.shares(story)} | {str(s["share_floor5"]) for s in FACTS.shares(story)} \
        | {FACTS.norm(s["ratio"]) for s in FACTS.shares(story)}
    figures = FACTS.measured(story)
    counts = {_norm(c.get("value")) for c in story.get("counts") or [] if isinstance(c, dict)}
    head = len(text) if where in UP_FRONT else (len(text) // 4 if where == "blog" else
                                                 min(len(text), 140) if where == "post" else 0)
    seen = set()
    full, text = text, _prose(text)
    marks = {m.end() - 3 for m in LIST_MARK.finditer(text)}   # where a numbered list's "2. " starts its number
    for m in NUM.finditer(text):
        n = _norm(m.group())
        after = text[m.end():m.end() + 3]
        word = re.match(r"\w*", text[m.start():]).group()
        if HEX.fullmatch(word) and re.search(r"[a-f]", word):    # a commit hash (030e9f1), not a number
            continue
        if any(m.start() <= k < m.end() for k in marks) and re.match(r"\s*[.)]", text[m.end():m.end() + 2]):
            continue                                              # a numbered list's marker, not a claim
        if n in ("0", "1") or re.match(r"\s*(st|nd|rd|th)\b", after) or (n, m.start() < head) in seen:
            continue
        seen.add((n, m.start() < head))
        before = text[max(0, m.start() - 1):m.start()]
        if before in ("v", "#") or re.match(r"\.\d", after):    # a version (v0.2, 0.1.12) or an issue number
            continue
        if n not in allowed:
            out.append(("truth", f"{m.group()} isn't in the story's facts or what its measurements prove"))
        elif m.start() < head and n in figures and n not in counts and not (re.match(r"\s*(%|x\b|×)", after) and n in proven):
            out.append(("order", f"{m.group()} is an exact before/after figure before the story: lead with the share, "
                                  f"reveal it in the middle"))
    for m in TIMES_WORD.finditer(text):           # "ten times faster": a ratio in words is a number too
        n = FACTS.WORDS[m.group(1).lower()]
        if n not in allowed:
            out.append(("truth", f"'{m.group()}' isn't what the story's measurements prove"))
    if not metric_rate:
        for m in WRONG_SPEED.finditer(text):
            out.append(("said", f"'{m.group()}' for a time change: say '% less time' or 'Nx faster'"))
    for m in CHEAPER_X.finditer(text):
        out.append(("said", f"'{m.group()}' is ambiguous: say '% less' or 'a quarter of the cost'"))
    low = full.lower()
    for name in [*(story.get("private") or []), *private]:
        name = str(name).strip()
        if len(name) >= 3 and re.search(rf"(?<!\w){re.escape(name.lower())}(?!\w)", low):
            out.append(("privacy", f"names {name!r}, which is private"))
    for rule, pat, msg in NEVER:
        if re.search(pat, text, re.I):
            out.append((rule, msg))
    if where == "note":
        if re.search(r"https?://", text):
            out.append(("note", "a link in a connection note reads as spam"))
        if len(text) > 300:
            out.append(("note", f"{len(text)} characters: a note is at most 300"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="guard.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("text")
    c.add_argument("--story", required=True)
    c.add_argument("--where", required=True, choices=WHERES)
    c.add_argument("--private", help="a file of private names, one per line")
    c.add_argument("--rate", action="store_true", help="a rate changed (fps, req/s): '% faster' is right")
    a = ap.parse_args(argv)
    private = Path(a.private).read_text().splitlines() if a.private else ()
    bad = check(Path(a.text).read_text(), json.loads(Path(a.story).read_text()), a.where, private, a.rate)
    for rule, msg in bad:
        print(f"{rule}: {msg}")
    print("ok" if not bad else f"{len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
