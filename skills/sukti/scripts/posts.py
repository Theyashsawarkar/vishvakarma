#!/usr/bin/env python3
"""sūkti: check a story's LinkedIn and X posts (posts.json) against its facts, the platforms and maryādā.

  posts.py check POSTS.json --story STORY.json --link URL [--recent FILE]

From Python: check(posts, story, link, recent=()) -> (errors, warnings). Standard library only.
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINKEDIN_MAX, X_MAX, FOLD = 3000, 280, 140


def _sibling(skill, script):
    f = HERE.parent.parent / skill / "scripts" / f"{script}.py"
    if not f.is_file():
        raise SystemExit(f"sukti needs the {skill} skill beside it")
    spec = importlib.util.spec_from_file_location(f"{skill}_{script}", f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GUARD = _sibling("maryada", "guard")


def x_length(s):
    s = re.sub(r"https?://\S+", "x" * 23, s or "")
    return sum(2 if ord(c) > 0x2FFF else 1 for c in s)


def _opening(text, n=5):
    words = re.findall(r"[a-z0-9']+", (text or "").lower())
    return " ".join(words[:n])


def check(posts, story, link, recent=()):
    err, warn = [], []
    if not isinstance(posts, dict):
        return ["posts.json must be an object"], []
    li, x = str(posts.get("linkedin") or ""), str(posts.get("x") or "")
    if not li.strip() or not x.strip():
        return ["both a linkedin and an x post are needed"], []
    if len(li) > LINKEDIN_MAX:
        err.append(f"linkedin is {len(li)} characters; at most {LINKEDIN_MAX}")
    elif len(li) > 1600:
        warn.append(f"linkedin is {len(li)} characters; ~1,300 reads better")
    if x_length(x) > X_MAX:
        err.append(f"x is {x_length(x)} weighted characters; at most {X_MAX}")
    for name, text in (("linkedin", li), ("x", x)):
        if link and link not in text:
            err.append(f"{name} doesn't link the blog post ({link})")
        for rule, msg in GUARD.check(text, story, "post"):
            err.append(f"{name} ({rule}): {msg}")
        if text.count("?") > 2:
            warn.append(f"{name} asks {text.count('?')} questions; at most one real one")
        tags = re.findall(r"(?<!\w)#\w+", text)
        most = 3 if name == "linkedin" else 1
        if len(tags) > most:
            err.append(f"{name} has {len(tags)} hashtags; at most {most}, and only real topics")
        if len(re.findall(r"[\U0001F300-\U0001FAFF☀-➿]", text)) > 3:
            warn.append(f"{name} has many emoji; at most one to open reads as a person")
    first_x = x.strip().splitlines()[0] if x.strip() else ""
    for rule, msg in GUARD.check(first_x, story, "hook"):
        if rule == "order":
            err.append(f"x's first line ({rule}): {msg}")
    for name, text in (("linkedin", li), ("x", x)):
        o = _opening(text)
        if o and any(o == _opening(r) for r in recent):
            err.append(f"{name} opens like a recent post ('{o}…'): vary it")
    if _opening(li, 8) and _opening(li, 8) == _opening(x, 8):
        warn.append("linkedin and x open the same way: write each for its readers")
    return err, warn


def main(argv=None):
    ap = argparse.ArgumentParser(prog="posts.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("posts")
    c.add_argument("--story", required=True)
    c.add_argument("--link", default="")
    c.add_argument("--recent", help="a file of recent posts' first lines, one per line")
    a = ap.parse_args(argv)
    recent = Path(a.recent).read_text().splitlines() if a.recent else ()
    err, warn = check(json.loads(Path(a.posts).read_text()), json.loads(Path(a.story).read_text()), a.link, recent)
    for e in err:
        print(f"error: {e}")
    for w in warn:
        print(f"warning: {w}")
    print("ok" if not err else f"{len(err)} error(s)")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
