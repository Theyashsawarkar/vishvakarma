"""Self-tuning (ADR 14): what vishvakarma does on its own every day, so the stack keeps itself right.

- Updates: a source whose upstream moved is vetted; a clean change (nothing risky added) is taken, a risky one stays
  pinned and the user is told once. `[auto] updates = "off"` keeps them all manual.
- Listing: after `unused_days` of snapshots, a skill nobody used is listed by name only (still callable by name) in
  auto.toml; used again, it's listed in full again. stack.toml's own choices and `keep` (the doors) are never touched.
- Health: doctor's problems and failed steps become one desktop notification (not repeated while unchanged).

Every change is on the trail; the daily job (`vishvakarma daily`) commits it with stack.lock and auto.toml.
"""
import datetime as dt
import hashlib
import json
import os
import subprocess

from . import ops, trail
from . import stack as st
from .store import which

ACTIONS = ("name-only",)


def notify(title: str, body: str) -> None:
    if not st.auto_settings()["notify"] or not which("notify-send"):
        return
    try:
        subprocess.run(["notify-send", "-a", "vishvakarma", "-i", "vishvakarma", title, body], timeout=10,
                       capture_output=True)
    except (OSError, subprocess.TimeoutExpired):
        pass


def _auto_state() -> dict:
    return ops.load_state().get("auto", {})


def _save_auto_state(a: dict) -> None:
    state = ops.load_state()
    state["auto"] = a
    ops.save_state(state)


# ------------------------------------------------------------------ updates

def updates(dry: bool = False) -> dict:
    """Clean updates taken, risky ones held (and announced once per upstream commit)."""
    out = {"taken": [], "held": [], "errors": []}
    if st.auto_settings()["updates"] != "clean":
        return out
    stk = st.load()
    lock = st.read_lock()
    pins = lock.setdefault("sources", {})
    seen = _auto_state().get("held", {})
    moved = False
    for src in stk.sources:
        old = (pins.get(src.name) or {}).get("commit")
        try:
            st.checkout(src, old, dry=False)
            old = old or st.head(src)
            new = st.upstream(src)
        except (OSError, subprocess.TimeoutExpired) as e:
            out["errors"].append(f"{src.name}: {e}")
            continue
        if new == old:
            continue
        v = st.vet(src.dir, old, new, src.skills)
        flags: dict[str, int] = {}
        for risk, _, _ in v.flags:
            flags[risk] = flags.get(risk, 0) + 1
        pin = {"from": old, "to": new, "files": len(v.files), "flags": flags}
        if flags:
            out["held"].append({"source": src.name, **pin})
            if seen.get(src.name) != new and not dry:
                trail.record("update held (auto)", {src.name: [f"stays at {old[:9]}: {', '.join(flags)}"]}, pin=pin,
                             source=src.name)
                notify(f"vishvakarma: {src.name} update waits for you",
                       f"It adds {', '.join(f'{k} ({n})' for k, n in flags.items())}. Read it: vishvakarma update {src.name}")
                seen[src.name] = new
            continue
        out["taken"].append({"source": src.name, **pin})
        if dry:
            continue
        try:
            st.checkout(src, new, dry=False)
            pins[src.name] = {"repo": src.repo, "commit": new}
            if src.setup:
                st.run_setup(src)
                lock.setdefault("setup", {})[src.name] = new
            seen.pop(src.name, None)
            moved = True
            trail.record("update (auto, clean)", {src.name: [f"{old[:9]} -> {new[:9]}"]}, pin=pin, source=src.name)
        except (OSError, subprocess.TimeoutExpired) as e:
            out["errors"].append(f"{src.name}: {e}")
            st.checkout(src, old, dry=False)
    if moved:
        st.write_lock(lock)
    if not dry:
        a = _auto_state()
        a["held"] = seen
        _save_auto_state(a)
    return out


# ------------------------------------------------------------------ listing

def read_auto() -> dict:
    return st._toml(st.auto_file())


def write_auto(listing: dict[str, dict]) -> None:
    lines = ["# Written by vishvakarma (ADR 14): what it tuned on its own. stack.toml wins over anything here;",
             "# to keep a skill listed in full, add it to [auto] keep in stack.toml (or set its listing there).", ""]
    for name in sorted(listing):
        info = listing[name]
        lines += [f"[skills.{json.dumps(name)}]", f'listing = "{info["listing"]}"',
                  f"auto_reason = {json.dumps(info['reason'])}", f"auto_since = {json.dumps(info['since'])}", ""]
    path = st.auto_file()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip() + "\n")
    import tomllib
    with open(tmp, "rb") as f:
        tomllib.load(f)   # never write a file the next load can't read
    os.replace(tmp, path)


def listing(dry: bool = False, today: dt.date | None = None) -> dict:
    """Never-used skills to name-only after `unused_days` of snapshots; used again, back to full."""
    cfg = st.auto_settings()
    out = {"named": [], "restored": [], "status": ""}
    if not cfg["listing"]:
        out["status"] = "off"
        return out
    today = today or dt.date.today()
    days = cfg["unused_days"]
    snaps = [s for s in trail.snapshots() if (s.get("skill_use_7d") or {}).get("status") == "ok"]
    if not snaps:
        out["status"] = "no snapshots with skill use yet"
        return out
    first = dt.date.fromisoformat(snaps[0]["date"])
    if (today - first).days < days:
        out["status"] = f"waiting: {(today - first).days} of {days} days of history"
        return out
    since = today - dt.timedelta(days=days)
    recent = [s for s in snaps if dt.date.fromisoformat(s["date"]) >= since]
    used = {r["skill"] for s in recent for r in s["skill_use_7d"]["skills"] if r.get("uses_7d", 0) > 0}
    latest = recent[-1]["skill_use_7d"]["skills"] if recent else []
    mine = {n for n, v in (st._toml(st.stack_file()).get("skills") or {}).items() if "listing" in v}
    auto = {n: v for n, v in (read_auto().get("skills") or {}).items() if v.get("listing")}
    keep = set(cfg["keep"])
    new_auto = dict(auto)
    for name in list(auto):
        if name in used or name in mine or name in keep:
            new_auto.pop(name)
            out["restored"].append(name)
    for r in latest:
        name, source = r["skill"], r.get("source", "")
        if source not in ("userSettings", "claude.ai sync"):   # plugin skills can't be overridden one by one
            continue
        if name in used or name in mine or name in keep or name in new_auto or r.get("listing_tokens") == "-":
            continue
        new_auto[name] = {"listing": "name-only", "reason": f"not used in {days} days of snapshots",
                          "since": today.isoformat()}
        out["named"].append(name)
    out["status"] = "ok"
    if (out["named"] or out["restored"]) and not dry:
        write_auto({n: {"listing": v["listing"], "reason": v.get("reason", v.get("auto_reason", "")),
                        "since": v.get("since", v.get("auto_since", ""))} for n, v in new_auto.items()})
        trail.record("listing (auto)", {"name-only": out["named"], "listed again": out["restored"]})
    return out


# ------------------------------------------------------------------ the whole run

def run(dry: bool = False) -> dict:
    """Updates, listing, then a sync if anything moved, then health. Returns what happened."""
    result = {"updates": updates(dry), "listing": listing(dry)}
    changed = result["updates"]["taken"] or result["listing"]["named"] or result["listing"]["restored"]
    if changed and not dry:
        results, _ = ops.sync(why="sync (auto)")
        result["sync_errors"] = [f"{r.target.where}: {r.error}" for r in results if r.error]
    notes, problems, _ = ops.diagnose()
    problems += result["updates"]["errors"] + result.get("sync_errors", [])
    result["problems"] = problems
    if not dry:
        a = _auto_state()
        digest = hashlib.sha1("\n".join(sorted(problems)).encode()).hexdigest() if problems else ""
        if problems and a.get("problems") != digest:
            notify("vishvakarma: the agent setup needs a look",
                   "; ".join(problems[:3]) + (f" (+{len(problems) - 3} more)" if len(problems) > 3 else "") +
                   ". vishvakarma doctor")
            trail.record("health (auto)", errors=problems)
        a["problems"] = digest
        a["last_run"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        _save_auto_state(a)
    return result
