"""The trail (ADR 13): what vishvakarma changed, and what the setup looked like and cost each day, kept as
plain files so they can be read, grepped and committed.

    <log dir>/changes.jsonl          one JSON line per action that changed something (sync, update, pack, use, off/on)
    <log dir>/daily/YYYY-MM-DD.json   a snapshot: the setup (counts, pins, packs, projects, the always-on cost), each
                                      skill's use (Claude Code's /skill-doctor) and the day's spend (ccusage), when
                                      those commands are installed

The log dir is `[log] dir` in stack.toml (put it inside your stack's git repo to keep the history), else
~/.local/state/vishvakarma/log. `vishvakarma snapshot --commit` commits it there (and pushes with `[log] push = true`).
Diagnostics still go to stderr and the journal; this is data. Standard library only.
"""
import datetime as dt
import json
import os
import re
import socket
import subprocess
import sys

from . import VERSION
from .store import config_dir, state_dir, which


def settings() -> dict:
    from . import stack as st
    try:
        return st.raw().get("log") or {}
    except ValueError:
        return {}


def log_dir() -> str:
    d = settings().get("dir")
    return os.path.expanduser(str(d)) if d else os.path.join(state_dir(), "log")


def changes_file() -> str:
    return os.path.join(log_dir(), "changes.jsonl")


def who() -> str:
    """Who ran this: the login/timer unit, an AI agent, or a person at a terminal."""
    if os.environ.get("INVOCATION_ID"):
        return "systemd"
    if os.environ.get("CLAUDECODE") or os.environ.get("CODEX_SANDBOX") or os.environ.get("OPENCODE"):
        return "agent"
    return "terminal" if sys.stdin.isatty() else "script"


def stack_rev() -> str:
    r = subprocess.run(["git", "-C", config_dir(), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    dirty = subprocess.run(["git", "-C", config_dir(), "status", "--porcelain", "--", "stack.toml", "stack.lock"],
                           capture_output=True, text=True).stdout.strip()
    return (r.stdout.strip() + ("+dirty" if dirty else "")) if r.returncode == 0 else ""


def record(action: str, changes: dict[str, list[str]] | None = None, errors: list[str] | None = None, **extra) -> bool:
    """Appends one line when something changed or failed; a no-op sync leaves no trace. Returns whether it wrote."""
    changes = {k: v for k, v in (changes or {}).items() if v}
    errors = [e for e in (errors or []) if e]
    if not changes and not errors and not extra.get("always"):
        return False
    extra.pop("always", None)
    entry = {"ts": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "host": socket.gethostname(),
             "version": VERSION, "by": who(), "action": action, "argv": sys.argv[1:], "cwd": os.getcwd(),
             "stack": stack_rev(), "changes": changes, "errors": errors, **extra}
    try:
        os.makedirs(log_dir(), exist_ok=True)
        with open(changes_file(), "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
        return True
    except OSError as e:   # the trail never stops the work
        print(f"vishvakarma: couldn't write the trail: {e}", file=sys.stderr)
        return False


def read_changes(n: int = 0) -> list[dict]:
    try:
        with open(changes_file(), encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
    except (OSError, ValueError):
        return []
    return rows[-n:] if n else rows


# ------------------------------------------------------------------ the day's snapshot

SKILL_ROW = re.compile(r"^\s{2}(\S+)\s{2,}(.+?)\s{2,}(~\d+|< 20|-)\s{2,}(\S+)\s{2,}(\d+)×\s{2,}(.+?)\s*$")


def parse_skill_doctor(text: str) -> list[dict]:
    """Rows of `claude -p /skill-doctor`: name, source, listing cost, 7-day tokens, uses, last used."""
    out = []
    for line in text.splitlines():
        m = SKILL_ROW.match(line)
        if m:
            name, source, ctx, toks, uses, last = m.groups()
            out.append({"skill": name, "source": source.strip(), "listing_tokens": ctx, "tokens_7d": toks,
                        "uses_7d": int(uses), "last_used": last})
    return out


def skill_usage(timeout: int = 180) -> tuple[list[dict], str]:
    if not settings().get("skill_doctor", True) or not which("claude"):
        return [], "skipped"
    try:
        r = subprocess.run(["claude", "-p", "/skill-doctor"], capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, cwd=os.path.expanduser("~"))
    except (OSError, subprocess.TimeoutExpired) as e:
        return [], f"failed: {e}"
    rows = parse_skill_doctor(r.stdout)
    return rows, "ok" if rows else f"no rows (exit {r.returncode})"


def spend(day: dt.date, timeout: int = 180) -> tuple[dict, str]:
    """The day's tokens and cost from ccusage (its prices; on a subscription it's what the usage would cost)."""
    if not settings().get("ccusage", True) or not which("ccusage"):
        return {}, "skipped"
    ymd = day.strftime("%Y%m%d")
    try:
        daily = json.loads(subprocess.run(["ccusage", "daily", "--json", "--offline", "--since", ymd, "--until", ymd],
                                          capture_output=True, text=True, timeout=timeout).stdout or "{}")
        sess = json.loads(subprocess.run(["ccusage", "session", "--json", "--offline", "--since", ymd, "--until", ymd],
                                         capture_output=True, text=True, timeout=timeout).stdout or "{}")
    except (OSError, subprocess.TimeoutExpired, ValueError) as e:
        return {}, f"failed: {e}"
    t = daily.get("totals") or {}
    sessions = sess.get("session") or []
    cost = lambda s: sum(m.get("cost", 0) for m in s.get("modelBreakdowns", []))
    costs = sorted((cost(s) for s in sessions), reverse=True)
    total_tokens = t.get("totalTokens") or 0
    models: dict[str, float] = {}
    for d in daily.get("daily", []):
        for m in d.get("modelBreakdowns", []):
            models[m["modelName"]] = round(models.get(m["modelName"], 0) + m.get("cost", 0), 4)
    return {"cost_usd": round(t.get("totalCost", 0), 4), "tokens": total_tokens,
            "input": t.get("inputTokens", 0), "output": t.get("outputTokens", 0),
            "cache_write": t.get("cacheCreationTokens", 0), "cache_read": t.get("cacheReadTokens", 0),
            "cache_read_share": round(t.get("cacheReadTokens", 0) / total_tokens, 4) if total_tokens else 0,
            "sessions": len(sessions), "top_session_cost_usd": round(costs[0], 4) if costs else 0,
            "top3_share": round(sum(costs[:3]) / sum(costs), 4) if costs and sum(costs) else 0,
            "models": models}, "ok"


def setup_state() -> dict:
    from . import ops
    from . import stack as st
    w = ops.wanted()
    notes, problems, _ = ops.diagnose()
    lock = st.read_lock().get("sources", {})
    state = ops.load_state()
    budget = next((int(re.search(r"≈ (\d+)", n).group(1)) for n in notes + problems if "always-on" in n and "≈" in n), None)
    listing: dict[str, int] = {}
    for v in w.stack.listing.values():
        listing[v] = listing.get(v, 0) + 1
    return {"version": VERSION, "stack": stack_rev(),
            "skills": {"all": len(w.all_skills), "everywhere": len(w.skills), "per_project": len(w.elsewhere),
                       "listing": listing},
            "always_on_description_tokens": budget,
            "servers": sorted(s.name for s in w.servers),
            "plugins_everywhere": sorted(p.id for p in w.stack.plugins if p.pack in w.everywhere),
            "plugins_per_project": sorted(p.id for p in w.stack.plugins if p.pack not in w.everywhere),
            "packs_everywhere": sorted(w.everywhere),
            "projects": {ops.short(r): v.get("packs", []) for r, v in state.get("projects", {}).items()},
            "sources": {n: (v or {}).get("commit", "")[:12] for n, v in sorted(lock.items())},
            "doctor_problems": problems}


def snapshot(day: dt.date | None = None, usage: bool = True) -> dict:
    """Today's setup, plus yesterday's spend (a finished day) and the skills' 7-day use."""
    today = dt.date.today()
    day = day or today
    spent_day = day - dt.timedelta(days=1) if day == today else day
    data = {"date": day.isoformat(), "taken": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "host": socket.gethostname(), "setup": setup_state()}
    if usage:
        cost, cs = spend(spent_day)
        skills, ss = skill_usage()
        data["spend"] = {"day": spent_day.isoformat(), "status": cs, **cost}
        data["skill_use_7d"] = {"status": ss, "skills": skills,
                                "never_used": sorted(s["skill"] for s in skills if s["uses_7d"] == 0)}
    data["changes_that_day"] = sum(1 for c in read_changes() if c.get("ts", "").startswith(day.isoformat()))
    return data


def write_snapshot(data: dict) -> str:
    folder = os.path.join(log_dir(), "daily")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{data['date']}.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)
    return path


def commit(message: str, push: bool) -> str:
    """Commits the log dir if it's in a git repo (and pushes when asked). Returns what happened."""
    d = log_dir()
    top = subprocess.run(["git", "-C", d, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if top.returncode != 0:
        return "not in a git repo: kept on disk only"
    root = top.stdout.strip()
    paths = [os.path.relpath(d, root)]
    for f in ("stack.lock", "auto.toml", "packs.toml"):   # what the daily run may have changed besides the trail
        p = os.path.join(config_dir(), f)
        if os.path.exists(p) and os.path.realpath(p).startswith(os.path.realpath(root) + os.sep):
            paths.append(os.path.relpath(p, root))
    subprocess.run(["git", "-C", root, "add", "--", *paths], capture_output=True)
    if subprocess.run(["git", "-C", root, "diff", "--cached", "--quiet"]).returncode == 0:
        return "nothing new to commit"
    r = subprocess.run(["git", "-C", root, "commit", "-q", "-m", message], capture_output=True, text=True)
    if r.returncode != 0:
        return f"commit failed: {(r.stderr or r.stdout).strip()[-200:]}"
    if push:
        p = subprocess.run(["git", "-C", root, "push", "-q"], capture_output=True, text=True, timeout=120)
        return "committed and pushed" if p.returncode == 0 else f"committed; push failed: {(p.stderr or '').strip()[-200:]}"
    return "committed"


def snapshots(days: int = 0) -> list[dict]:
    folder = os.path.join(log_dir(), "daily")
    try:
        names = sorted(n for n in os.listdir(folder) if n.endswith(".json"))
    except OSError:
        return []
    out = []
    for n in names[-days:] if days else names:
        try:
            with open(os.path.join(folder, n), encoding="utf-8") as f:
                out.append(json.load(f))
        except (OSError, ValueError):
            pass
    return out
