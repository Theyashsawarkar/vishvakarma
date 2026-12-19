"""vishvakarma's commands."""
import json
import os
import sys

from . import VERSION, ops
from .store import REPO, config_dir, move_former, servers, set_off, skills

HELP = f"""vishvakarma {VERSION}: skills and tools for every AI agent on this machine

  vishvakarma                 what there is: skills, MCP servers, agents
  vishvakarma ui              the app: every skill, tool and agent; sync, doctor, test, turn off
  vishvakarma sync [-n]       give every agent all of it (-n: only say what would change)
  vishvakarma doctor          check every agent has everything; exit 1 if not
  vishvakarma off NAME        turn a skill or tool off for every agent (`vishvakarma on NAME` undoes it)
  vishvakarma unsync          take back everything vishvakarma added
  vishvakarma new NAME        start a skill of your own in {os.path.join(config_dir(), "skills")}
  vishvakarma path [NAME]     where the skills (or one skill) live

The stack (stack.toml beside your skills; ADR 9):
  vishvakarma packs           every pack, what's in it, where it's on
  vishvakarma pack NAME on|off   a pack on (or off) in every session
  vishvakarma use [PACK...]   packs on in this project only (--auto: by its dependencies; --off PACK)
  vishvakarma update [NAME]   move sources to their newest commit, after showing what each brings in (-y: accept)
  vishvakarma tools [--install]  the command-line tools the stack needs, and installing the missing ones

The trail (ADR 13; `[log] dir` in stack.toml keeps it in your stack's git repo):
  vishvakarma log [-n N] [--json]   what vishvakarma changed, when, why and who ran it
  vishvakarma snapshot [--commit]   today's setup, yesterday's spend (ccusage), skills' 7-day use (/skill-doctor)
  vishvakarma stats [--days N]      the snapshots as a trend

On its own (ADR 14; [auto] in stack.toml turns parts off):
  vishvakarma auto [-n]             take clean updates, tune the listing from use, report problems (-n: only say)
  vishvakarma daily                 snapshot, auto, then commit (and push) the trail: what the daily timer runs
  vishvakarma scout [--now]         the well-starred skill and plugin repos the stack doesn't have (weekly; never installs)

Skills are folders with a SKILL.md (the open Agent Skills format): Vayu's
ship in {os.path.join(REPO, "skills")}, yours go in {os.path.join(config_dir(), "skills")}.
MCP servers come from mcp.toml there and in {config_dir()}."""


def run_sync(dry: bool, quiet: bool, take_back: bool = False, why: str = "") -> int:
    results, w = ops.sync(dry=dry, take_back=take_back, why=why)
    failed = 0
    for r in results:
        label = f"{r.target.agent.label} ({ops.short(r.target.path)})"
        if r.error:
            print(f"{label}: {r.error}", file=sys.stderr)
            failed += 1
        elif r.changes or not quiet:
            print(f"{label}: " + ("; ".join(r.changes) if r.changes else "up to date"))
    if w.missing and not quiet and not take_back:
        print("not installed, so not given to agents: " + ", ".join(f"{s.name} ({s.command})" for s in w.missing))
    return 1 if failed else 0


def doctor() -> int:
    notes, problems, summary = ops.diagnose()
    for n in notes:
        print("· " + n)
    for p in problems:
        print("✗ " + p)
    if not problems:
        print("✓ " + summary)
    return 1 if problems else 0


def overview() -> int:
    w = ops.wanted()
    print("Skills:")
    for s in w.all_skills:
        flag = f"  ✗ {'; '.join(s.problems)}" if s.problems else "  (off)" if s.name in w.off["skills"] else ""
        where = "" if s.pack in w.everywhere else f"  [pack {s.pack}: per project]"
        print(f"  {s.name:<24} {s.origin:<6} {s.description[:80]}{'…' if len(s.description) > 80 else ''}{flag}{where}")
    if not w.all_skills:
        print("  (none)")
    print("MCP servers:")
    for s in w.all_servers:
        note = "  (off)" if s.name in w.off["servers"] else "" if s.installed() else "  (not installed)"
        print(f"  {s.name:<16} {s.command} {' '.join(s.args)}{note}")
    print("Agents: " + (", ".join(dict.fromkeys(t.agent.label for t in ops.targets())) or "none found"))
    return 0


SKELETON = """---
name: {name}
description: What this skill does and when an agent should use it (agents pick skills by this line).
---

# {name}

Steps the agent follows, in order. Put helper scripts in scripts/ and refer
to them by path relative to this file.
"""


def new_skill(name: str) -> str:
    """Creates ~/.config/vishvakarma/skills/NAME/SKILL.md from the template; returns its path."""
    folder = os.path.join(config_dir(), "skills", name)
    if os.path.exists(folder):
        raise FileExistsError(f"{ops.short(folder)} already exists")
    os.makedirs(folder)
    path = os.path.join(folder, "SKILL.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(SKELETON.format(name=name))
    return path


def new(name: str) -> int:
    from .store import NAME_RE
    if not NAME_RE.match(name):
        print("vishvakarma: a skill's name is lowercase letters, digits and dashes", file=sys.stderr)
        return 1
    try:
        path = new_skill(name)
    except FileExistsError as e:
        print(f"vishvakarma: {e}", file=sys.stderr)
        return 1
    print(f"{ops.short(path)}: edit it, then `vishvakarma sync`")
    return 0


def kinds_of(name: str) -> list[str]:
    """Where a name lives: a skill, a tool (MCP server), or both (a tool with its own skill)."""
    return [kind for kind, items in (("skills", skills()), ("servers", servers()))
            if any(s.name == name for s in items)]


def switch(name: str, is_off: bool) -> int:
    kinds = kinds_of(name)
    if not kinds:
        print(f"vishvakarma: no skill or tool called {name}", file=sys.stderr)
        return 1
    for kind in kinds:  # a tool and its skill go off (and on) together
        set_off(kind, name, is_off)
    print(f"{name} {'off' if is_off else 'on'} for every agent")
    return run_sync(dry=False, quiet=True, why=f"{'off' if is_off else 'on'} {name}")


def packs_cmd() -> int:
    from . import stack as st
    w = ops.wanted()
    here = ops.load_state().get("projects", {})
    root = st.project_root(os.getcwd())
    detected = st.detect(w.stack, root)
    for p in sorted(w.stack.packs.values(), key=lambda p: (p.name != "core", p.name)):
        where = "everywhere" if p.name in w.everywhere else \
            ", ".join(ops.short(r) for r, v in here.items() if p.name in v.get("packs", [])) or "off"
        sk = [s.name for s in w.all_skills if s.pack == p.name]
        pl = [x.id for x in w.stack.plugins if x.pack == p.name]
        sv = [x.name for x in w.all_servers if x.pack == p.name]
        hint = "  (this project would use it: `vishvakarma use --auto`)" if p.name in detected and p.name not in w.everywhere else ""
        print(f"{p.name:<10} {where}{hint}")
        if p.description:
            print(f"           {p.description}")
        for label, items in (("skills", sk), ("plugins", pl), ("servers", sv)):
            if items:
                print(f"           {label}: {', '.join(items)}")
    return 0


def pack_cmd(name: str, on: bool) -> int:
    from . import stack as st
    if name not in st.load().packs:
        print(f"vishvakarma: no pack called {name}", file=sys.stderr)
        return 1
    st.set_everywhere(name, on)
    print(f"pack {name} {'on' if on else 'off'} everywhere")
    return run_sync(dry=False, quiet=True, why=f"pack {name} {'on' if on else 'off'}")


def use_cmd(rest: list[str]) -> int:
    off_, add, auto, dry, quiet = [], [], False, False, False
    it = iter(rest)
    for a in it:
        if a == "--off":
            off_.append(next(it, ""))
        elif a == "--auto":
            auto = True
        elif a in ("-n", "--dry-run"):
            dry = True
        elif a in ("-q", "--quiet"):
            quiet = True
        else:
            add.append(a)
    try:
        changes, packs = ops.use(os.getcwd(), add, off_, auto or not (add or off_), dry, quiet)
    except (ValueError, OSError) as e:
        if quiet:   # the SessionStart hook: never a noisy start
            return 0
        print(f"vishvakarma: {e}", file=sys.stderr)
        return 1
    if quiet:
        if changes:
            print(f"vishvakarma: packs {', '.join(packs)} on here (next session has their skills and plugins)")
        return 0
    for c in changes:
        print("  " + c)
    print(f"packs here: {', '.join(packs) or 'none beyond the ones on everywhere'}")
    return 0


def update_cmd(rest: list[str]) -> int:
    from . import stack as st
    from . import trail
    yes = "-y" in rest or "--yes" in rest
    names = [a for a in rest if not a.startswith("-")]
    stk = st.load()
    lock = st.read_lock()
    pins = lock.setdefault("sources", {})
    picked = [s for s in stk.sources if not names or s.name in names]
    if names and len(picked) != len(names):
        print(f"vishvakarma: no source called {', '.join(set(names) - {s.name for s in picked})}", file=sys.stderr)
        return 1
    moved = 0
    for src in picked:
        try:
            st.checkout(src, (pins.get(src.name) or {}).get("commit"), dry=False)
            old = st.head(src)
            new = st.upstream(src)
        except OSError as e:
            print(f"{src.name}: {e}", file=sys.stderr)
            continue
        if new == old:
            print(f"{src.name}: up to date ({old[:9]})")
            continue
        v = st.vet(src.dir, old, new, src.skills)
        print(f"{src.name}: " + v.report())
        flags: dict[str, int] = {}
        for risk, _, _ in v.flags:
            flags[risk] = flags.get(risk, 0) + 1
        pin = {"from": old, "to": new, "files": len(v.files), "flags": flags}
        if not yes:
            if not sys.stdin.isatty():
                print("  not moved: run with -y to accept, after reading the above")
                trail.record("update not taken", {src.name: [f"stays at {old[:9]}"]}, pin=pin, source=src.name)
                continue
            if input("  move to it? [y/N] ").strip().lower() not in ("y", "yes"):
                trail.record("update declined", {src.name: [f"stays at {old[:9]}"]}, pin=pin, source=src.name)
                continue
        trail.record("update", {src.name: [f"{old[:9]} -> {new[:9]}"]}, pin=pin, source=src.name)
        st.checkout(src, new, dry=False)
        pins[src.name] = {"repo": src.repo, "commit": new}
        if src.setup:
            print("  " + st.run_setup(src))
            lock.setdefault("setup", {})[src.name] = new
        moved += 1
    if moved:
        st.write_lock(lock)
        print(f"{moved} source(s) moved; stack.lock updated (commit it). Syncing.")
        return run_sync(dry=False, quiet=True, why="sync after update")
    return 0


def tools_cmd(install: bool) -> int:
    import subprocess
    from . import stack as st
    bad = 0
    for t in st.load().tools:
        ok = t.installed()
        print(f"{'✓' if ok else '✗'} {t.name}" + ("" if ok else f"  install: {t.install or '(no install command)'}"))
        if not ok and install and t.install:
            r = subprocess.run(t.install, shell=True)
            ok = r.returncode == 0 and t.installed()
            print(f"  {'installed' if ok else 'install failed'}")
        bad += not ok
    return 1 if bad else 0


def log_cmd(rest: list[str]) -> int:
    from . import trail
    n = int(rest[rest.index("-n") + 1]) if "-n" in rest and rest.index("-n") + 1 < len(rest) else 20
    rows = trail.read_changes(n)
    if "--json" in rest:
        for r in rows:
            print(json.dumps(r, ensure_ascii=False))
        return 0
    if not rows:
        print(f"nothing in the trail yet ({ops.short(trail.changes_file())})")
        return 0
    for r in rows:
        count = sum(len(v) for v in r.get("changes", {}).values())
        head = f"{r['ts'][:16].replace('T', ' ')}  {r['action']:<20} by {r.get('by', '?'):<8} v{r.get('version', '?')}"
        head += f"  stack {r['stack']}" if r.get("stack") else ""
        print(head + (f"  ✗ {len(r['errors'])} error(s)" if r.get("errors") else ""))
        for where, items in r.get("changes", {}).items():
            print(f"    {where}: " + "; ".join(items[:6]) + (f" … +{len(items) - 6}" if len(items) > 6 else ""))
        if r.get("pin"):
            flags = ", ".join(f"{k} {v}" for k, v in r["pin"].get("flags", {}).items()) or "nothing risky"
            print(f"    vetted: {r['pin'].get('files', 0)} file(s); {flags}")
        if r.get("note"):
            print("    " + r["note"])
        for k, v in (r.get("refs") or {}).items():
            print(f"    {k}: {', '.join(v) if isinstance(v, list) else v}")
        if not count and not r.get("errors") and not r.get("note"):
            print("    (no changes)")
        for e in r.get("errors", []):
            print(f"    ✗ {e}")
    print(f"\n{ops.short(trail.changes_file())}")
    return 0


def snapshot_cmd(rest: list[str]) -> int:
    import datetime as dt
    from . import trail
    day = dt.date.fromisoformat(rest[rest.index("--date") + 1]) if "--date" in rest else None
    data = trail.snapshot(day, usage="--no-usage" not in rest)
    path = trail.write_snapshot(data)
    s = data["setup"]
    print(f"{ops.short(path)}: {s['skills']['everywhere']} skills everywhere, {s['skills']['per_project']} per project, "
          f"always-on ≈ {s['always_on_description_tokens']} tokens, {len(s['doctor_problems'])} doctor problem(s)")
    if "spend" in data:
        sp = data["spend"]
        print(f"  spend {sp['day']}: {sp.get('status')}" + (f", ${sp.get('cost_usd', 0):.2f}, {sp.get('sessions', 0)} session(s), "
                                                             f"cache reads {100 * sp.get('cache_read_share', 0):.1f}%"
                                                             if sp.get("status") == "ok" else ""))
        su = data["skill_use_7d"]
        print(f"  skill use: {su['status']}, {len(su['skills'])} skills, {len(su['never_used'])} never used in 7 days")
    if "--commit" in rest:
        cfg = trail.settings()
        print("  " + trail.commit(f"Trail: snapshot {data['date']}", push=bool(cfg.get("push"))))
    return 0


def stats_cmd(rest: list[str]) -> int:
    from . import trail
    days = int(rest[rest.index("--days") + 1]) if "--days" in rest else 14
    snaps = trail.snapshots(days)
    if not snaps:
        print("no snapshots yet: vishvakarma snapshot (a timer takes one daily)")
        return 0
    print(f"{'date':<11} {'always-on':>9} {'skills':>7} {'plugins':>8} {'spend day':<11} {'cost $':>8} {'sessions':>8} "
          f"{'cache rd':>8} {'top3':>5} {'changes':>7}")
    for d in snaps:
        s, sp = d["setup"], d.get("spend") or {}
        ok = sp.get("status") == "ok"
        cost = f"{sp.get('cost_usd', 0):.2f}" if ok else "-"
        sessions = str(sp.get("sessions", 0)) if ok else "-"
        cache = f"{100 * sp.get('cache_read_share', 0):.1f}%" if ok else "-"
        top3 = f"{100 * sp.get('top3_share', 0):.0f}%" if ok else "-"
        print(f"{d['date']:<11} {str(s.get('always_on_description_tokens') or '-'):>9} {s['skills']['everywhere']:>7} "
              f"{len(s.get('plugins_everywhere', [])):>8} {sp.get('day', '-'):<11} {cost:>8} {sessions:>8} "
              f"{cache:>8} {top3:>5} {d.get('changes_that_day', 0):>7}")
    last = snaps[-1].get("skill_use_7d") or {}
    used = sorted((x for x in last.get("skills", []) if x["uses_7d"]), key=lambda x: -x["uses_7d"])[:8]
    if used:
        print("\nmost used skills (7 days): " + ", ".join(f"{x['skill']} {x['uses_7d']}×" for x in used))
    if last.get("never_used"):
        print(f"never used in 7 days ({len(last['never_used'])}): " + ", ".join(last["never_used"][:12]) +
              (" …" if len(last["never_used"]) > 12 else ""))
    return 0


def print_auto(r: dict, dry: bool) -> None:
    u, li = r["updates"], r["listing"]
    say = "would take" if dry else "took"
    for x in u["taken"]:
        print(f"update: {say} {x['source']} {x['from'][:9]} -> {x['to'][:9]} ({x['files']} file(s), nothing risky)")
    for x in u["held"]:
        print(f"update: held {x['source']} at {x['from'][:9]}: adds " + ", ".join(f"{k} {n}" for k, n in x["flags"].items()))
    for e in u["errors"]:
        print(f"update: ✗ {e}")
    if not (u["taken"] or u["held"] or u["errors"]):
        print("updates: every source is at its newest" if st_auto()["updates"] == "clean" else "updates: manual ([auto] updates)")
    print(f"listing: {li['status']}" + (f"; name-only: {', '.join(li['named'])}" if li["named"] else "") +
          (f"; listed again: {', '.join(li['restored'])}" if li["restored"] else ""))
    pr = r.get("projects") or {}
    if pr.get("repos"):
        print(f"projects: {pr['repos']} repo(s) checked" + (", packs on in " + "; ".join(
            f"{x['repo']} ({', '.join(x['packs'])})" for x in pr["enrolled"]) if pr["enrolled"] else ", all up to date"))
    tl = r.get("tools") or {}
    for x in tl.get("updated", []):
        print(f"tool: updated {x}")
    for x in tl.get("behind", []):
        print(f"tool: behind: {x}")
    sc = r.get("scout") or {}
    if sc:
        print(f"scout: {sc.get('status')}" + (f", {len(sc['new'])} new: " + ", ".join(
            f"{x['repo']} ★{x['stars']}" for x in sc["new"][:5]) if sc.get("new") else ""))
    print("health: " + ("✓ no problems" if not r["problems"] else "✗ " + "; ".join(r["problems"])))


def scout_cmd(rest: list[str]) -> int:
    import json as _json
    import os as _os
    from . import auto, trail
    if "--now" in rest:
        r = auto.scout(force=True)
        print(f"scout: {r['status']}")
    path = _os.path.join(trail.log_dir(), "scout.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = _json.load(f)
    except (OSError, ValueError):
        print("no scouting yet: it runs weekly with the daily job (vishvakarma scout --now runs it)")
        return 0
    print(f"candidates found {data['date']} (none installed; vet one with gh, then add it to stack.toml):")
    for x in data["candidates"]:
        print(f"  ★{x['stars']:<7} {x['repo']:<44} {x['license'] or '?':<12} pushed {x['pushed']}  {x['description'][:70]}")
    return 0


def st_auto() -> dict:
    from . import stack as st
    return st.auto_settings()


def auto_cmd(rest: list[str]) -> int:
    from . import auto
    dry = "-n" in rest or "--dry-run" in rest
    r = auto.run(dry=dry)
    print_auto(r, dry)
    return 1 if r["problems"] else 0


def daily_cmd(rest: list[str]) -> int:
    from . import auto, trail
    code = snapshot_cmd([a for a in rest if a != "--commit"])
    r = auto.run()
    print_auto(r, False)
    cfg = trail.settings()
    print(trail.commit(f"Trail: daily {__import__('datetime').date.today().isoformat()}", push=bool(cfg.get("push"))))
    return code


def main(argv: list[str]) -> int:
    move_former()
    cmd, rest = (argv[0], argv[1:]) if argv else ("", [])
    if cmd in ("-h", "--help", "help"):
        print(HELP)
        return 0
    if cmd == "--version":
        print(VERSION)
        return 0
    if "--help" in rest or "-h" in rest:
        print(HELP)
        return 0
    if cmd == "":
        return overview()
    if cmd == "ui":
        from .tui import run
        return run()
    if cmd == "sync":
        return run_sync(dry="-n" in rest or "--dry-run" in rest, quiet="-q" in rest or "--quiet" in rest)
    if cmd == "doctor":
        return doctor()
    if cmd == "unsync":
        return run_sync(dry="-n" in rest, quiet=False, take_back=True, why="unsync")
    if cmd in ("off", "on") and len(rest) == 1:
        return switch(rest[0], cmd == "off")
    if cmd == "new" and len(rest) == 1:
        return new(rest[0])
    if cmd == "packs":
        return packs_cmd()
    if cmd == "pack" and len(rest) == 2 and rest[1] in ("on", "off"):
        return pack_cmd(rest[0], rest[1] == "on")
    if cmd == "use":
        return use_cmd(rest)
    if cmd == "update":
        return update_cmd(rest)
    if cmd == "tools":
        return tools_cmd("--install" in rest)
    if cmd == "log":
        return log_cmd(rest)
    if cmd == "snapshot":
        return snapshot_cmd(rest)
    if cmd == "stats":
        return stats_cmd(rest)
    if cmd == "auto":
        return auto_cmd(rest)
    if cmd == "daily":
        return daily_cmd(rest)
    if cmd == "scout":
        return scout_cmd(rest)
    if cmd == "path":
        if rest:
            match = [s for s in skills() if s.name == rest[0]]
            if not match:
                print(f"vishvakarma: no skill {rest[0]}", file=sys.stderr)
                return 1
            print(match[0].path)
        else:
            print(os.path.join(REPO, "skills"))
            print(os.path.join(config_dir(), "skills"))
        return 0
    print(f"vishvakarma: unknown command {cmd!r}\n\n{HELP}", file=sys.stderr)
    return 2
