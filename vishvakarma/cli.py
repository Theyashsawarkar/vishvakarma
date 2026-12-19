"""vishvakarma's commands."""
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

Skills are folders with a SKILL.md (the open Agent Skills format): Vayu's
ship in {os.path.join(REPO, "skills")}, yours go in {os.path.join(config_dir(), "skills")}.
MCP servers come from mcp.toml there and in {config_dir()}."""


def run_sync(dry: bool, quiet: bool, take_back: bool = False) -> int:
    results, w = ops.sync(dry=dry, take_back=take_back)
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
    return run_sync(dry=False, quiet=True)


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
    return run_sync(dry=False, quiet=True)


def use_cmd(rest: list[str]) -> int:
    off_, add, auto, dry = [], [], False, False
    it = iter(rest)
    for a in it:
        if a == "--off":
            off_.append(next(it, ""))
        elif a == "--auto":
            auto = True
        elif a in ("-n", "--dry-run"):
            dry = True
        else:
            add.append(a)
    try:
        changes, packs = ops.use(os.getcwd(), add, off_, auto or not (add or off_), dry)
    except (ValueError, OSError) as e:
        print(f"vishvakarma: {e}", file=sys.stderr)
        return 1
    for c in changes:
        print("  " + c)
    print(f"packs here: {', '.join(packs) or 'none beyond the ones on everywhere'}")
    return 0


def update_cmd(rest: list[str]) -> int:
    from . import stack as st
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
        v = st.vet(src.dir, old, new)
        print(f"{src.name}: " + v.report())
        if not yes:
            if not sys.stdin.isatty():
                print("  not moved: run with -y to accept, after reading the above")
                continue
            if input("  move to it? [y/N] ").strip().lower() not in ("y", "yes"):
                continue
        st.checkout(src, new, dry=False)
        pins[src.name] = {"repo": src.repo, "commit": new}
        if src.setup:
            print("  " + st.run_setup(src))
            lock.setdefault("setup", {})[src.name] = new
        moved += 1
    if moved:
        st.write_lock(lock)
        print(f"{moved} source(s) moved; stack.lock updated (commit it). Syncing.")
        return run_sync(dry=False, quiet=True)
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
        return run_sync(dry="-n" in rest, quiet=False, take_back=True)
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
