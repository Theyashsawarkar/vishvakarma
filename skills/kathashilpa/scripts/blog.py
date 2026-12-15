#!/usr/bin/env python3
"""kathāśilpa: check a blog post (blog.json) against its story's facts and maryādā's rules.

  blog.py check BLOG.json --story STORY.json [--categories a,b] [--series s]

From Python: check(blog, story, categories=None, series=None) -> (errors, warnings). Standard library only.
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE_MAX, SUMMARY_MAX, MIN_WORDS, MAX_WORDS = 90, 200, 500, 1500


def _sibling(skill, script):
    f = HERE.parent.parent / skill / "scripts" / f"{script}.py"
    if not f.is_file():
        raise SystemExit(f"kathashilpa needs the {skill} skill beside it")
    spec = importlib.util.spec_from_file_location(f"{skill}_{script}", f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GUARD = _sibling("maryada", "guard")


def check(blog, story, categories=None, series=None):
    err, warn = [], []
    if not isinstance(blog, dict):
        return ["blog.json must be an object"], []
    for k in ("title", "summary", "category", "body"):
        if not isinstance(blog.get(k), str) or not blog[k].strip():
            err.append(f"{k} is missing")
    if err:
        return err, warn
    title, summary, body = blog["title"].strip(), blog["summary"].strip(), blog["body"]
    if len(title) > TITLE_MAX:
        err.append(f"title is {len(title)} characters; at most {TITLE_MAX}")
    if title.endswith("?"):
        warn.append("title is a question: statements win on average; keep the question for the post's end")
    if len(summary) > SUMMARY_MAX:
        err.append(f"summary is {len(summary)} characters; at most {SUMMARY_MAX}")
    if categories and blog["category"] not in categories:
        err.append(f"category must be one of {', '.join(categories)}")
    if blog.get("series") and series is not None and blog["series"] not in series:
        err.append(f"series must be empty or one of {', '.join(series) or '(none)'}")
    words = len(re.findall(r"\w+", body))
    if not MIN_WORDS <= words <= MAX_WORDS:
        err.append(f"the post is {words} words; write {MIN_WORDS}-{MAX_WORDS}")
    prose = re.sub(r"(?ms)^(```|~~~).*?^\1[^\n]*$", "", body)
    if re.search(r"^# ", prose, re.M):
        err.append("no '# ' title line: the title shows above; use '## ' for sections")
    if len(re.findall(r"^## ", prose, re.M)) < 2:
        warn.append("fewer than two '## ' sections: a story reads better in parts")
    if re.search(r"^\+\+\+\s*$", body, re.M):
        err.append("the body can't contain a '+++' line")
    for where, text in (("title", title), ("title", summary), ("blog", body)):
        for rule, msg in GUARD.check(text, story, where):
            err.append(f"{'title' if text is title else 'summary' if text is summary else 'body'} ({rule}): {msg}")
    figures = GUARD.FACTS.measured(story)
    if figures and not any(GUARD.FACTS.norm(n) in figures for n in re.findall(r"\d[\d,]*(?:\.\d+)?", prose)):
        warn.append("the exact before -> after figures never appear: reveal them in the middle, with how they were measured")
    return err, warn


def main(argv=None):
    ap = argparse.ArgumentParser(prog="blog.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("blog")
    c.add_argument("--story", required=True)
    c.add_argument("--categories")
    c.add_argument("--series")
    a = ap.parse_args(argv)
    err, warn = check(json.loads(Path(a.blog).read_text()), json.loads(Path(a.story).read_text()),
                      a.categories.split(",") if a.categories else None,
                      a.series.split(",") if a.series is not None else None)
    for e in err:
        print(f"error: {e}")
    for w in warn:
        print(f"warning: {w}")
    print("ok" if not err else f"{len(err)} error(s)")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
