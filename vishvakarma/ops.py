"""What vishvakarma does, as data: the command line prints it, the app shows it."""
import glob
import json
import os
import select
import subprocess
import time
from dataclasses import dataclass, field

from . import VERSION
from . import stack as st
from .agents import ALL, Agent, Context, link_skills, read_json, write_json, write_text, read_text
from .store import HOME, Server, Skill, off, servers, skills, state_dir, which


def short(path: str) -> str:
    home = os.path.expanduser("~")
    return "~" + path[len(home):] if path.startswith(home) else path


# ------------------------------------------------------------------ state

def state_file() -> str:
    return os.path.join(state_dir(), "state.json")


def load_state() -> dict:
    try:
        with open(state_file(), encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(state: dict) -> None:
    os.makedirs(state_dir(), exist_ok=True)
    tmp = state_file() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, sort_keys=True)
    os.replace(tmp, state_file())


def synced_at() -> float | None:
    try:
        return os.path.getmtime(state_file())
    except OSError:
        return None


# ------------------------------------------------------------------ what to give

@dataclass
class Wanted:
    skills: list[Skill]          # valid, on, and in a pack that's on everywhere: given to every agent
    servers: list[Server]        # installed, on, pack on everywhere
    missing: list[Server]        # on but not installed
    all_skills: list[Skill]      # everything, off and broken ones too
    all_servers: list[Server]
    off: dict[str, set[str]]
    stack: object = None
    everywhere: set = field(default_factory=lambda: {"core"})
    elsewhere: list[Skill] = field(default_factory=list)   # in packs a project turns on


def wanted(write: bool = False) -> Wanted:
    o = off()
    stk = st.load()
    every = st.everywhere(stk)
    sk, sv = skills(dry=not write), servers()
    good = [s for s in sk if not s.problems and s.name not in o["skills"]]
    return Wanted([s for s in good if s.pack in every],
                  [s for s in sv if s.installed() and s.name not in o["servers"] and s.pack in every],
                  [s for s in sv if not s.installed() and s.name not in o["servers"]],
                  sk, sv, o, stk, every, [s for s in good if s.pack not in every])


# ------------------------------------------------------------------ agents

@dataclass
class Target:
    agent: Agent
    path: str

    @property
    def key(self) -> str:
        return f"{self.agent.key}:{self.path}"

    @property
    def where(self) -> str:
        vesha = os.path.join(os.path.expanduser("~"), ".local/state/vesha/profiles") + "/"
        return "vesha: " + self.path[len(vesha):] if self.path.startswith(vesha) else short(self.path)


def targets() -> list[Target]:
    return [Target(a, t) for a in ALL if a.present() for t in a.targets()]


@dataclass
class Result:
    target: Target
    changes: list[str] = field(default_factory=list)
    error: str = ""

    @property
    def pending(self) -> list[str]:
        """Changes a sync would make (skips are the user's own things winning, not work to do)."""
        return [c for c in self.changes if not c.startswith("skip ")]


@dataclass
class SourcesTarget:
    """The stack's sources as a pseudo-target, so a sync reports cloning and pinning like any agent."""
    path: str = ""

    @property
    def key(self) -> str:
        return "sources"

    @property
    def where(self) -> str:
        return short(st.sources_dir())

    @property
    def agent(self):
        class A:
            key, label = "sources", "Sources"
        return A


def sync(dry: bool = False, take_back: bool = False, only: str | None = None,
         why: str = "") -> tuple[list[Result], Wanted]:
    """Gives every agent (or only the target whose key is `only`) what vishvakarma has; take_back removes it.
    A real sync that changed something is written to the trail, as `why` (sync, unsync, off NAME...)."""
    out: list[Result] = []
    if not take_back and not only:
        stk = st.load()
        if stk.sources:
            r = Result(SourcesTarget(st.sources_dir()))
            changes, errors = st.ensure_sources(stk, dry)
            r.changes, r.error = changes, "; ".join(errors)
            out.append(r)
    w = wanted(write=not dry)
    sk, sv = ([], []) if take_back else (w.skills, w.servers)
    empty = st.Stack({}, [], [], {}, {}, {}, [], {}, {}, {}, [], 0)
    ctx = Context(empty if take_back else w.stack, w.everywhere)
    state = load_state()
    for t in targets():
        if only and t.key != only:
            continue
        r = Result(t)
        try:
            r.changes, owned = t.agent.sync(t.path, sk, sv, state.get(t.key, {}), dry, ctx)
            if not dry:
                state[t.key] = owned
        except (OSError, ValueError) as e:
            r.error = str(e)
        out.append(r)
    projects = state.get("projects", {})
    for root in list(projects):
        if only:
            break
        r = Result(Target(ProjectAgent(), root))
        try:
            packs = [] if take_back else projects[root].get("packs", [])
            r.changes, projects[root] = use_project(root, packs, projects[root], w, dry)
        except (OSError, ValueError) as e:
            r.error = str(e)
        out.append(r)
        if not projects[root].get("packs"):
            del projects[root]
    if not dry:
        clean = {k: v for k, v in state.items() if k != "projects" and isinstance(v, dict) and any(v.values())}
        if projects:
            clean["projects"] = projects
        save_state(clean)
        from . import trail
        trail.record(why or ("unsync" if take_back else "sync"),
                     {f"{r.target.agent.label} ({r.target.where})": r.pending for r in out},
                     [f"{r.target.agent.label} ({r.target.where}): {r.error}" for r in out if r.error])
    return out, w


# ------------------------------------------------------------------ packs in one project

class ProjectAgent:
    key, label = "project", "Project"


def git_exclude(root: str) -> str | None:
    """The repo's .git/info/exclude (worktrees too), or None outside git."""
    import subprocess
    r = subprocess.run(["git", "rev-parse", "--git-path", "info/exclude"], cwd=root, capture_output=True, text=True)
    if r.returncode != 0:
        return None
    path = r.stdout.strip()
    return path if os.path.isabs(path) else os.path.join(root, path)


EXCLUDE_BEGIN, EXCLUDE_END = "# >>> vishvakarma packs >>>", "# <<< vishvakarma packs <<<"


def use_project(root: str, packs: list[str], owned: dict, w: Wanted, dry: bool) -> tuple[list[str], dict]:
    """Turns `packs` on in the project at `root`, for Claude Code: their skills linked into .claude/skills,
    their plugins enabled in .claude/settings.local.json, their MCP servers in ~/.claude.json's entry for the
    project; all of it kept out of git by .git/info/exclude. An empty list takes it all back."""
    from .agents import Claude, replace_block
    changes: list[str] = []
    unknown = [p for p in packs if p not in w.stack.packs]
    if unknown:
        raise ValueError(f"no pack called {', '.join(unknown)} (vishvakarma packs lists them)")
    skills_dir = os.path.join(root, ".claude", "skills")
    want_skills = [s for s in w.elsewhere if s.pack in packs]
    ch, linked = link_skills(skills_dir, want_skills, owned.get("skills", []), dry)
    changes += ch
    # plugins
    local = os.path.join(root, ".claude", "settings.local.json")
    data = read_json(local)
    enabled = data.setdefault("enabledPlugins", {})
    want_plugins = [p.id for p in w.stack.plugins if p.pack in packs and p.pack not in w.everywhere]
    for pid in want_plugins:
        if enabled.get(pid) is not True:
            changes.append(f"enable plugin {pid} here")
            enabled[pid] = True
    for pid in [p for p in owned.get("plugins", []) if p not in want_plugins]:
        if pid in enabled:
            changes.append(f"drop plugin {pid} here")
            del enabled[pid]
    if not enabled:
        del data["enabledPlugins"]
    if (data or os.path.exists(local)) and not dry and json_changed(local, data):
        write_json(local, data)
    # MCP servers in packs
    claude = Claude()
    cfg_path = claude.config_file(claude.home)
    cfg = read_json(cfg_path)
    entry = cfg.setdefault("projects", {}).setdefault(root, {})
    table = entry.setdefault("mcpServers", {})
    want_servers = {s.name: claude.server_spec(s) for s in w.all_servers
                    if s.pack in packs and s.pack not in w.everywhere and s.installed() and s.name not in w.off["servers"]}
    from .agents import merge_servers
    more, mc = merge_servers(table, want_servers, owned.get("mcp", []))
    changes += [c.replace("server", "server here", 1) for c in more]
    if more and not dry:
        write_json(cfg_path, cfg)
    # the packs' guideline rules, scoped by their own `paths:`
    rules_dir = os.path.join(root, ".claude", "rules")
    want_rules = {n: f for n, f in w.stack.rules.items()
                  if w.stack.rule_packs.get(n, "core") in packs and w.stack.rule_packs.get(n, "core") not in w.everywhere
                  and os.path.exists(f)}
    # Copies, not links: Claude Code doesn't load a path-scoped rule that links outside the repo (measured,
    # and its docs say so). Each copy carries a marker line; one without it is the project's own and stays.
    rules_now = []
    for name, src in want_rules.items():
        dst = os.path.join(rules_dir, f"{name}.md")
        rules_now.append(name)
        body = rule_copy(src)
        current = read_text(dst) if os.path.isfile(dst) and not os.path.islink(dst) else None
        if current == body:
            continue
        if os.path.lexists(dst) and not (os.path.islink(dst) or (current and RULE_MARK in current)):
            changes.append(f"skip rule {name}: {dst} is the project's own")
            rules_now.remove(name)
            continue
        changes.append(f"{'update' if current else 'add'} rule {name}")
        if not dry:
            os.makedirs(rules_dir, exist_ok=True)
            if os.path.islink(dst):
                os.unlink(dst)
            write_text(dst, body)
    for name in [n for n in owned.get("rules", []) if n not in rules_now]:
        dst = os.path.join(rules_dir, f"{name}.md")
        if os.path.islink(dst) or (os.path.isfile(dst) and RULE_MARK in read_text(dst)):
            changes.append(f"remove rule {name}")
            if not dry:
                os.unlink(dst)
    # keep it out of git
    excl = git_exclude(root)
    if excl:
        lines = [".claude/settings.local.json"] if want_plugins else []
        lines += [f".claude/skills/{n}" for n in linked]
        lines += [f".claude/rules/{n}.md" for n in rules_now]
        text = read_text(excl)
        new = replace_block(text, EXCLUDE_BEGIN, EXCLUDE_END, "\n".join(lines))
        if new != text:
            changes.append("update .git/info/exclude")
            if not dry:
                write_text(excl, new)
    return changes, {"packs": sorted(packs), "skills": linked, "plugins": want_plugins, "mcp": mc, "rules": rules_now}


RULE_MARK = "<!-- vishvakarma: a copy of "


def rule_copy(src: str) -> str:
    """The rule's text with a marker after its front matter (so it stays the first thing in the file)."""
    text = read_text(src)
    mark = f"{RULE_MARK}{short(src)}; vishvakarma sync refreshes it, edit the original -->\n"
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            cut = text.index("\n", end + 1) + 1 if "\n" in text[end + 1:] else len(text)
            return text[:cut] + mark + text[cut:]
    return mark + text


def json_changed(path: str, data: dict) -> bool:
    return read_json(path) != data


def use(root: str, add: list[str], remove: list[str], auto: bool, dry: bool = False,
        quiet: bool = False) -> tuple[list[str], list[str]]:
    """Changes which packs are on in the project at `root`. (changes, packs now on)
    quiet (the SessionStart hook): outside a git repo, or with nothing new to add, return at once."""
    root = st.project_root(root)
    state = load_state()
    projects = state.setdefault("projects", {})
    owned = projects.get(root, {})
    if quiet:
        if not os.path.exists(os.path.join(root, ".git")) or os.path.realpath(root) == os.path.realpath(HOME):
            return [], owned.get("packs", [])
        stk = st.load()
        new = set(st.detect(stk, root)) - set(owned.get("packs", [])) - st.everywhere(stk)
        if not new and not add and not remove:
            return [], owned.get("packs", [])
    w = wanted(write=not dry)
    packs = set(owned.get("packs", [])) | set(add) | (set(st.detect(w.stack, root)) if auto else set())
    packs -= set(remove)
    packs -= w.everywhere
    changes, now = use_project(root, sorted(packs), owned, w, dry)
    if not dry:
        from . import trail
        trail.record("use", {short(root): changes}, packs=now["packs"])
        if now["packs"]:
            projects[root] = now
        else:
            projects.pop(root, None)
        if not projects:
            state.pop("projects", None)
        save_state(state)
    return changes, now["packs"]


def diagnose() -> tuple[list[str], list[str], str]:
    """(notes, problems, summary): what `vishvakarma doctor` reports."""
    results, w = sync(dry=True)
    problems = [f"skill {s.name}: {p}" for s in w.all_skills for p in s.problems]
    problems += [f"server {s.name}: `{s.command}` isn't installed" for s in w.missing]
    real = [r for r in results if r.target.agent.key in {a.key for a in ALL} - {"agents"}]
    if not real:
        problems.append("no agent found (claude, codex, gemini, opencode)")
    notes = []
    for r in results:
        label = f"{r.target.agent.label} ({short(r.target.path)})"
        if r.error:
            problems.append(f"{label}: {r.error}")
        # Yours winning over vishvakarma's is how it should be: a note, not a fault.
        notes += [f"{label}: {c}" for c in r.changes if c.startswith("skip ")]
        if r.pending:
            problems.append(f"{label}: out of date ({'; '.join(r.pending)}); run `vishvakarma sync`")
    agents = sorted({r.target.agent.label for r in results if r.target.agent.key in {a.key for a in ALL}},
                    key=[a.label for a in ALL].index)
    n2, p2 = stack_checks(w)
    notes += n2
    problems += p2
    summary = f"{len(w.skills)} skill(s) and {len(w.servers)} server(s) in every agent: " + ", ".join(agents)
    return notes, problems, summary


def plugin_skill_chars(config: str, ids: list[str]) -> int:
    """Description characters of the skills inside enabled plugins (what they add to every session)."""
    from .store import frontmatter
    data = read_json(os.path.join(config, "plugins", "installed_plugins.json")).get("plugins") or {}
    total = 0
    for pid in ids:
        for inst in data.get(pid, [])[:1]:
            for f in glob.glob(os.path.join(inst.get("installPath", ""), "**", "SKILL.md"), recursive=True):
                try:
                    total += len(frontmatter(open(f, encoding="utf-8").read()).get("description", ""))
                except OSError:
                    pass
    return total


def stack_checks(w: Wanted) -> tuple[list[str], list[str]]:
    """The stack's own health: pins, tools, plugins outside it, folders nobody manages, the token budget."""
    from .agents import Claude
    notes, problems = [], []
    lock = st.read_lock().get("sources", {})
    for src in w.stack.sources:
        pin = (lock.get(src.name) or {}).get("commit")
        head = st.head(src)
        if not head:
            problems.append(f"source {src.name}: not cloned; run `vishvakarma sync`")
        elif pin and head != pin:
            problems.append(f"source {src.name}: at {head[:9]}, locked at {pin[:9]}; run `vishvakarma sync`")
    for t in w.stack.tools:
        if not t.installed():
            problems.append(f"tool {t.name}: not installed" + (f" (install: {t.install})" if t.install else ""))
        elif not t.healthy():
            problems.append(f"tool {t.name}: its health check fails (`{t.health}`)")
    claude = Claude()
    settings = read_json(os.path.join(claude.home, "settings.json"))
    declared = {p.id for p in w.stack.plugins}
    enabled = [i for i, on in (settings.get("enabledPlugins") or {}).items() if on]
    stray = [i for i in enabled if i not in declared]
    if stray and w.stack.plugins:
        notes.append("plugins enabled outside the stack: " + ", ".join(stray) + " (declare them in stack.toml to keep them)")
    state = load_state()
    for agent_dir, key in ((os.path.join(claude.home, "skills"), f"claude:{claude.home}"),
                           (os.path.join(HOME, ".agents", "skills"), f"agents:{os.path.join(HOME, '.agents')}")):
        owned = set((state.get(key) or {}).get("skills", []))
        if os.path.isdir(agent_dir):
            loose = [e for e in sorted(os.listdir(agent_dir)) if not e.startswith(".") and e not in owned and e != "synced"
                     and e not in w.stack.external]
            if loose:
                notes.append(f"not managed by vishvakarma in {short(agent_dir)}: " + ", ".join(loose))
    if w.stack.budget:
        listed = [s for s in w.skills if w.stack.listing.get(s.name, "on") == "on"]   # name-only/off: no description
        chars = sum(len(s.description) for s in listed) + plugin_skill_chars(claude.home, enabled)
        tokens = chars // 4
        line = f"always-on skill descriptions ≈ {tokens} tokens (budget {w.stack.budget})"
        (problems if tokens > w.stack.budget else notes).append(line)
    return notes, problems


# ------------------------------------------------------------------ testing a server

def probe(server: Server, timeout: float = 15.0) -> tuple[bool, str, list[str]]:
    """Starts the MCP server, does the handshake and lists its tools: (ok, message, tool names)."""
    cmd, args, env = server.for_agent("vishvakarma")
    path = which(cmd)
    if not path:
        return False, f"`{cmd}` isn't installed", []
    started = time.monotonic()
    try:
        p = subprocess.Popen([path, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             env={**os.environ, **env}, text=True, bufsize=1)
    except OSError as e:
        return False, str(e), []
    try:
        def send(msg):
            p.stdin.write(json.dumps(msg) + "\n")
            p.stdin.flush()

        def answer(want_id):
            while True:
                left = timeout - (time.monotonic() - started)
                if left <= 0 or not select.select([p.stdout], [], [], left)[0]:
                    raise TimeoutError(f"no answer in {timeout:.0f} s")
                line = p.stdout.readline()
                if not line:
                    raise ConnectionError("it exited")
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if msg.get("id") == want_id:
                    if "error" in msg:
                        raise ConnectionError(msg["error"].get("message", "error"))
                    return msg.get("result") or {}

        send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                         "clientInfo": {"name": "vishvakarma", "version": VERSION}}})
        info = answer(1)
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tools = [t.get("name", "?") for t in answer(2).get("tools", [])]
        name = (info.get("serverInfo") or {}).get("name", server.name)
        return True, f"{name} answered in {time.monotonic() - started:.1f} s", tools
    except (TimeoutError, ConnectionError, OSError, ValueError) as e:
        return False, str(e), []
    finally:
        try:
            p.kill()
            p.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            pass
