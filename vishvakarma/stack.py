"""The declared stack: everything an agent gets beyond Vayu's own skills and
servers, written down in files you keep in git (ADR 9).

    ~/.config/vishvakarma/stack.toml          yours (a private repo, usually)
    ~/.local/share/vishvakarma.d/*.toml       fragments other tools drop in (dotfiles, Kīrti, ...)
    ~/.config/vishvakarma/stack.lock          the exact commit of every source (JSON, written by vishvakarma)

Sections (all optional):

    [packs.NAME]        description, always = true|false, detect = { deps = [...], files = [...] }
    [sources.NAME]      repo (owner/name, URL or path), skills = ["path/in/repo", ...], pack, setup (a command)
    [plugins."id@mp"]   repo (the marketplace's GitHub repo), pack, options = {...}
    [servers.NAME]      as in mcp.toml, plus url = "https://..." for a remote server, and pack
    [skills.NAME]       pack (for a Vayu skill or one of yours; default "core"), listing ("on", "name-only",
                        "user-invocable-only" or "off": Claude Code's skillOverrides; any skill, a plugin's too)
    [rules.NAME]        file: a Markdown rule linked into Claude Code's rules/ (its `paths:` frontmatter scopes it)
    [overrides.NAME]    description: replaces a skill's description without forking it
    [hooks.NAME]        event, command, matcher, timeout, status, async (runs in the background), if (a permission
                        rule like "Bash(git *)": the hook only runs when it matches)
    [claude]            settings.json keys to keep set (cleanupPeriodDays, statusLine, ...)
    [tools.NAME]        check (a command that succeeds when installed), install, health (a command that succeeds
                        when the tool works), current + latest (commands printing its version and the newest one)
    [external]          skills = [...]: skills a tool's own CLI keeps (doctor counts them, never touches them)
    [budget]            description_tokens: doctor warns when the always-on skills cost more

The user's file wins over fragments, key by key. Standard library only.
"""
import glob
import json
import os
import re
import shlex
import subprocess
import tomllib
from dataclasses import dataclass, field

from .store import HOME, config_dir, state_dir

CORE = "core"


def data_home() -> str:
    return os.environ.get("XDG_DATA_HOME") or os.path.join(HOME, ".local", "share")


def stack_file() -> str:
    return os.path.join(config_dir(), "stack.toml")


def lock_file() -> str:
    return os.path.join(config_dir(), "stack.lock")


def fragments_dir() -> str:
    return os.path.join(data_home(), "vishvakarma.d")


def sources_dir() -> str:
    return os.path.join(data_home(), "vishvakarma-sources")


def overrides_dir() -> str:
    return os.path.join(state_dir(), "overrides")


def _toml(path: str) -> dict:
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        return {}
    except tomllib.TOMLDecodeError as e:
        raise ValueError(f"{path}: {e}") from e


def merge(base: dict, more: dict) -> dict:
    """Tables merge key by key; anything else in `more` replaces."""
    out = dict(base)
    for k, v in more.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def auto_file() -> str:
    """What vishvakarma tuned on its own (ADR 14): between the fragments and stack.toml, so yours always wins."""
    return os.path.join(config_dir(), "auto.toml")


def defaults_file() -> str:
    """Vayu's defaults: packs for common stacks and their guideline rules (the lowest layer; everything wins over it)."""
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "defaults.toml")


def _rebase(d: dict, base: str) -> dict:
    """A rule's relative `file` is relative to the file that declares it."""
    for r in (d.get("rules") or {}).values():
        f = r.get("file")
        if isinstance(f, str) and not f.startswith(("~", "/")):
            r["file"] = os.path.join(base, f)
    return d


def raw() -> dict:
    data: dict = _rebase(_toml(defaults_file()), os.path.dirname(defaults_file()))
    for path in sorted(glob.glob(os.path.join(fragments_dir(), "*.toml"))):
        data = merge(data, _rebase(_toml(path), os.path.dirname(path)))
    data = merge(data, _toml(auto_file()))
    return merge(data, _rebase(_toml(stack_file()), config_dir()))


DOORS = ["shilpa", "vega", "vidhi", "agni-pariksha", "kirti"]


def auto_settings(d: dict | None = None) -> dict:
    """[auto]: what runs on its own. Everything on by default; set a key false to keep it manual."""
    a = ((d if d is not None else raw()).get("auto")) or {}
    return {"packs": a.get("packs", True), "updates": a.get("updates", "clean"), "listing": a.get("listing", True),
            "unused_days": int(a.get("unused_days", 30)), "keep": list(dict.fromkeys(DOORS + list(a.get("keep", [])))),
            "notify": a.get("notify", True)}


# ------------------------------------------------------------------ model

@dataclass
class Pack:
    name: str
    description: str = ""
    always: bool = False
    deps: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)


@dataclass
class Source:
    name: str
    repo: str
    skills: list[str]
    pack: str = CORE
    setup: str = ""

    @property
    def url(self) -> str:
        r = self.repo
        if os.path.isabs(os.path.expanduser(r)) or r.startswith(("http://", "https://", "git@", "file://")):
            return os.path.expanduser(r)
        return f"https://github.com/{r}"

    @property
    def dir(self) -> str:
        return os.path.join(sources_dir(), self.name)


@dataclass
class Plugin:
    id: str
    repo: str = ""
    pack: str = CORE
    options: dict = field(default_factory=dict)

    @property
    def marketplace(self) -> str:
        return self.id.split("@", 1)[1] if "@" in self.id else ""


@dataclass
class Hook:
    name: str
    event: str
    command: str
    matcher: str = ""
    timeout: int | None = None
    status: str = ""
    background: bool = False
    condition: str = ""

    def entry(self) -> dict:
        h = {"type": "command", "command": self.command}
        if self.condition:
            h["if"] = self.condition
        if self.timeout:
            h["timeout"] = self.timeout
        if self.background:
            h["async"] = True
        if self.status:
            h["statusMessage"] = self.status
        e = {"hooks": [h]}
        if self.matcher:
            e["matcher"] = self.matcher
        return e


@dataclass
class Tool:
    name: str
    check: str
    install: str = ""
    health: str = ""
    current: str = ""
    latest: str = ""
    update: str = ""

    def _run(self, cmd: str, timeout: int = 60) -> tuple[bool, str]:
        try:
            r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
            return r.returncode == 0, (r.stdout or "").strip()
        except (OSError, subprocess.TimeoutExpired):
            return False, ""

    def installed(self) -> bool:
        return self._run(self.check, 20)[0]

    def healthy(self) -> bool:
        return self._run(self.health, 120)[0] if self.health else True

    def versions(self) -> tuple[str, str]:
        """(current, latest), the last word of each command's last line; empty when not configured or unknown."""
        if not (self.current and self.latest):
            return "", ""
        last = lambda out: (out.splitlines() or [""])[-1].split()[-1] if out.strip() else ""
        return last(self._run(self.current)[1]), last(self._run(self.latest)[1])


@dataclass
class Stack:
    packs: dict[str, Pack]
    sources: list[Source]
    plugins: list[Plugin]
    servers: dict[str, dict]
    skill_packs: dict[str, str]
    overrides: dict[str, str]
    hooks: list[Hook]
    claude: dict
    listing: dict[str, str]
    rules: dict[str, str]
    tools: list[Tool]
    budget: int
    rule_packs: dict[str, str] = field(default_factory=dict)
    projects: dict = field(default_factory=dict)
    scout: dict = field(default_factory=dict)
    external: list[str] = field(default_factory=list)

    def pack_of_skill(self, name: str, default: str = CORE) -> str:
        return self.skill_packs.get(name, default)


def load() -> Stack:
    d = raw()
    packs = {CORE: Pack(CORE, "Everywhere, always.", True)}
    for name, p in (d.get("packs") or {}).items():
        det = p.get("detect") or {}
        packs[name] = Pack(name, p.get("description", ""), bool(p.get("always", name == CORE)),
                           [str(x) for x in det.get("deps", [])], [str(x) for x in det.get("files", [])])
    sources = [Source(n, str(s["repo"]), [str(x) for x in s.get("skills", ["."])], s.get("pack", CORE), s.get("setup", ""))
               for n, s in (d.get("sources") or {}).items() if s.get("repo") and s.get("enabled", True)]
    plugins = [Plugin(i, p.get("repo", ""), p.get("pack", CORE), p.get("options") or {})
               for i, p in (d.get("plugins") or {}).items() if p.get("enabled", True)]
    hooks = [Hook(n, h["event"], h["command"], h.get("matcher", ""), h.get("timeout"), h.get("status", ""),
                  bool(h.get("async", False)), h.get("if", ""))
             for n, h in (d.get("hooks") or {}).items() if h.get("event") and h.get("command") and h.get("enabled", True)]
    if auto_settings(d)["packs"]:
        # A new project gets its packs when a session starts in it (in the background: it never holds up a start).
        hooks.append(Hook("vishvakarma-packs", "SessionStart", "~/.local/bin/vishvakarma use --auto --quiet",
                          "startup", 60, "", True))
    listing = {n: str(v["listing"]) for n, v in (d.get("skills") or {}).items()
               if v.get("listing") in ("on", "name-only", "user-invocable-only", "off")}
    rules = {n: os.path.expanduser(str(r["file"])) for n, r in (d.get("rules") or {}).items()
             if r.get("file") and r.get("enabled", True)}
    rule_packs = {n: r.get("pack", CORE) for n, r in (d.get("rules") or {}).items() if n in rules}
    tools = [Tool(n, t["check"], t.get("install", ""), t.get("health", ""), t.get("current", ""), t.get("latest", ""),
                  t.get("update", "")) for n, t in (d.get("tools") or {}).items() if t.get("check")]
    skill_packs = {n: s["pack"] for n, s in (d.get("skills") or {}).items() if "pack" in s}   # a listing line alone keeps the pack
    for s in sources:
        for sub in s.skills:
            skill_packs.setdefault(skill_folder_name(s, sub), s.pack)
    return Stack(packs, sources, plugins, d.get("servers") or {}, skill_packs,
                 {n: o["description"] for n, o in (d.get("overrides") or {}).items() if o.get("description")},
                 hooks, d.get("claude") or {}, listing, rules, tools,
                 int((d.get("budget") or {}).get("description_tokens", 0)), rule_packs,
                 d.get("projects") or {}, d.get("scout") or {}, list((d.get("external") or {}).get("skills", [])))


def skill_folder_name(src: Source, sub: str) -> str:
    sub = sub.strip("/")
    return src.name if sub in ("", ".") else os.path.basename(sub)


# ------------------------------------------------------------------ lock

def write_lock(lock: dict) -> None:
    os.makedirs(config_dir(), exist_ok=True)
    tmp = lock_file() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("// Written by vishvakarma: the exact commit of every source. Commit it with stack.toml.\n")
        json.dump(lock, f, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp, lock_file())


def _strip_comment(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not line.startswith("//"))


def read_lock_text(text: str) -> dict:
    return json.loads(_strip_comment(text) or "{}")


def read_lock() -> dict:
    try:
        with open(lock_file(), encoding="utf-8") as f:
            return read_lock_text(f.read())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


# ------------------------------------------------------------------ git

def git(*args: str, cwd: str | None = None, check: bool = True) -> str:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env, timeout=300)
    if check and r.returncode != 0:
        raise OSError(f"git {' '.join(args)}: {(r.stderr or r.stdout).strip()[:300]}")
    return r.stdout.strip()


def head(src: Source) -> str:
    return git("rev-parse", "HEAD", cwd=src.dir, check=False) if os.path.isdir(os.path.join(src.dir, ".git")) else ""


def checkout(src: Source, rev: str | None, dry: bool) -> tuple[list[str], str]:
    """Clones the source if needed and puts it at `rev` (or at its default branch's tip). (changes, sha)"""
    changes = []
    if not os.path.isdir(os.path.join(src.dir, ".git")):
        changes.append(f"clone {src.name} ({src.repo})")
        if dry:
            return changes, rev or ""
        os.makedirs(sources_dir(), exist_ok=True)
        git("clone", "--quiet", "--filter=blob:none", src.url, src.dir)
    now = head(src)
    if rev and now != rev:
        if dry:
            return changes + [f"check out {src.name} at {rev[:9]}"], rev
        known = subprocess.run(["git", "cat-file", "-e", f"{rev}^{{commit}}"], cwd=src.dir,
                               capture_output=True).returncode == 0
        if not known:
            git("fetch", "--quiet", "origin", cwd=src.dir)
        git("checkout", "--quiet", "--detach", rev, cwd=src.dir)
        changes.append(f"check out {src.name} at {rev[:9]}")
        now = rev
    return changes, now


def run_setup(src: Source) -> str:
    if not src.setup:
        return ""
    r = subprocess.run(src.setup, shell=True, cwd=src.dir, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise OSError(f"{src.name}: setup `{src.setup}` failed: {(r.stderr or r.stdout).strip()[-300:]}")
    return f"set up {src.name} ({src.setup})"


def ensure_sources(stack: Stack, dry: bool) -> tuple[list[str], list[str]]:
    """Every source cloned and at its locked commit; a new source is locked at its tip. (changes, errors)"""
    lock, changes, errors = read_lock(), [], []
    pins = lock.setdefault("sources", {})
    setups = lock.setdefault("setup", {})
    for src in stack.sources:
        pin = (pins.get(src.name) or {}).get("commit")
        try:
            ch, sha = checkout(src, pin, dry)
            changes += ch
            if not pin and sha:
                pins[src.name] = {"repo": src.repo, "commit": sha}
                changes.append(f"lock {src.name} at {sha[:9]}")
            if src.setup and sha and setups.get(src.name) != sha:
                if dry:
                    changes.append(f"set up {src.name} ({src.setup})")
                else:
                    changes.append(run_setup(src))
                    setups[src.name] = sha
        except (OSError, subprocess.TimeoutExpired) as e:
            errors.append(f"source {src.name}: {e}")
    for gone in [n for n in pins if n not in {s.name for s in stack.sources}]:
        changes.append(f"unlock {gone} (no longer in the stack)")
        if not dry:
            del pins[gone]
            setups.pop(gone, None)
    if not dry and (changes or not os.path.exists(lock_file())):
        write_lock(lock)
    return changes, errors


# ------------------------------------------------------------------ vetting an update

RISKS = [
    ("hooks", re.compile(r"\"hooks\"\s*:|^\s*hooks\s*:|^\s*\[\s*hooks|SessionStart|PreToolUse|PostToolUse|UserPromptSubmit")),
    ("MCP server", re.compile(r"mcpServers|\"mcp\"\s*:")),
    ("install script", re.compile(r"\"(pre|post)?install\"\s*:|\"prepare\"\s*:")),
    ("pipes a download into a shell", re.compile(r"(curl|wget)[^|\n]*\|\s*(ba|z)?sh")),
    ("runs other programs", re.compile(r"child_process|subprocess|os\.system|execSync|spawnSync|Popen\(")),
    ("network call", re.compile(r"\bfetch\(|requests\.(get|post)|urllib\.request|http\.request|axios\.|XMLHttpRequest")),
    ("eval", re.compile(r"\beval\(|new Function\(")),
    ("reads secrets", re.compile(r"\.ssh/|\.aws/credentials|id_rsa|GITHUB_TOKEN|process\.env\.[A-Z_]*(TOKEN|KEY|SECRET)")),
]
BINARY_EXT = (".exe", ".dll", ".so", ".dylib", ".bin", ".node", ".wasm")


@dataclass
class Vetting:
    old: str
    new: str
    files: list[str]
    flags: list[tuple[str, str, str]]  # (risk, file, the added line)

    def report(self) -> str:
        lines = [f"{self.old[:9]} → {self.new[:9]}: {len(self.files)} file(s) changed"]
        if not self.flags:
            lines.append("  nothing risky added (no hooks, MCP servers, install scripts, shell pipes, binaries or new network calls)")
        for risk in dict.fromkeys(r for r, _, _ in self.flags):
            hits = [(f, line) for r, f, line in self.flags if r == risk]
            lines.append(f"  ! {risk} ({len(hits)})")
            for f, line in hits[:4]:
                lines.append(f"      {f}: {line[:110]}")
        return "\n".join(lines)


def vet(repo_dir: str, old: str, new: str, paths: list[str] | None = None) -> Vetting:
    """What an update would bring in: changed files, and every added line that looks risky. With `paths` (the
    folders a source gives agents), only those count: code elsewhere in the repo never runs in an agent."""
    rng = f"{old}..{new}" if old else new
    scope = ["--", *[p.strip("/") or "." for p in paths]] if paths and "." not in [p.strip("/") or "." for p in paths] else []
    files = [f for f in git("diff", "--name-only", rng, *scope, cwd=repo_dir, check=False).splitlines() if f] if old else \
        git("ls-tree", "-r", "--name-only", new, *scope, cwd=repo_dir, check=False).splitlines()
    flags = []
    for f in files:
        if f.endswith(BINARY_EXT):
            flags.append(("binary file", f, "(binary)"))
    diff = git("diff", "--unified=0", "--no-color", rng, *scope, cwd=repo_dir, check=False) if old else \
        git("show", "--unified=0", "--no-color", "--format=", new, *scope, cwd=repo_dir, check=False)
    current = ""
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            for risk, pat in RISKS:
                if pat.search(line[1:]):
                    flags.append((risk, current, line[1:].strip()))
                    break
    return Vetting(old, new, files, flags)


def upstream(src: Source) -> str:
    git("fetch", "--quiet", "origin", cwd=src.dir)
    ref = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD", cwd=src.dir, check=False) or "origin/main"
    return git("rev-parse", ref, cwd=src.dir)


# ------------------------------------------------------------------ packs

def project_root(start: str) -> str:
    d = os.path.abspath(start)
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            return os.path.abspath(start)
        d = parent


def deps_of(root: str) -> set[str]:
    """Dependency names a project declares (package.json files, requirements, pyproject, go.mod), two levels deep."""
    out: set[str] = set()
    for pj in glob.glob(os.path.join(root, "package.json")) + glob.glob(os.path.join(root, "*", "package.json")) + \
            glob.glob(os.path.join(root, "*", "*", "package.json")):
        if "node_modules" in pj:
            continue
        try:
            with open(pj, encoding="utf-8") as f:
                p = json.load(f)
        except (OSError, ValueError):
            continue
        for k in ("dependencies", "devDependencies", "peerDependencies"):
            out |= set((p.get(k) or {}).keys())
    for req in glob.glob(os.path.join(root, "requirements*.txt")) + glob.glob(os.path.join(root, "pyproject.toml")):
        try:
            text = open(req, encoding="utf-8").read()
        except OSError:
            continue
        out |= {m.lower() for m in re.findall(r"^\s*\"?([A-Za-z0-9_.-]+)", text, re.M)}
    return out


def dep_matches(pattern: str, deps: set[str]) -> bool:
    """`expo` matches exactly; `@aws-sdk/*` matches by prefix."""
    if pattern.endswith("*"):
        return any(d.startswith(pattern[:-1]) for d in deps)
    return pattern in deps


def detect(stack: Stack, root: str) -> list[str]:
    """Packs whose detect rules match the project at `root`."""
    deps = deps_of(root)
    hit = []
    for p in stack.packs.values():
        if p.always:
            continue
        if any(dep_matches(d, deps) for d in p.deps) or any(glob.glob(os.path.join(root, f)) for f in p.files):
            hit.append(p.name)
    return hit


# ------------------------------------------------------------------ overrides

def overridden(name: str, folder: str, description: str, dry: bool) -> str:
    """A folder like `folder` whose SKILL.md carries `description`; its other entries link to the original."""
    out = os.path.join(overrides_dir(), name)
    if dry:
        return out
    with open(os.path.join(folder, "SKILL.md"), encoding="utf-8") as f:
        text = f.read()
    new = replace_description(text, description)
    os.makedirs(out, exist_ok=True)
    for entry in os.listdir(out):
        p = os.path.join(out, entry)
        if entry != "SKILL.md" and os.path.islink(p) and not os.path.exists(os.path.join(folder, entry)):
            os.unlink(p)
    for entry in os.listdir(folder):
        if entry == "SKILL.md":
            continue
        link = os.path.join(out, entry)
        target = os.path.join(folder, entry)
        if os.path.islink(link) and os.readlink(link) == target:
            continue
        if os.path.lexists(link):
            os.unlink(link)
        os.symlink(target, link)
    path = os.path.join(out, "SKILL.md")
    if not os.path.exists(path) or open(path, encoding="utf-8").read() != new:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
    return out


def replace_description(text: str, description: str) -> str:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return text
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return text
    head_, out, skipping = lines[1:end], [], False
    for line in head_:
        if re.match(r"^description:", line):
            out.append("description: " + json.dumps(description, ensure_ascii=False) + "\n")
            skipping = True
            continue
        if skipping and (line.startswith((" ", "\t")) or not line.strip()):
            continue
        skipping = False
        out.append(line)
    return lines[0] + "".join(out) + "".join(lines[end:])


def quote(cmd: list[str]) -> str:
    return " ".join(shlex.quote(c) for c in cmd)


# ------------------------------------------------------------------ packs on everywhere

def packs_file() -> str:
    return os.path.join(config_dir(), "packs.toml")


def everywhere(stack: Stack) -> set[str]:
    """Packs given to every session: core, the ones marked always, and what `vishvakarma pack` changed."""
    d = _toml(packs_file())
    on = {CORE} | {p.name for p in stack.packs.values() if p.always} | set(d.get("on", []))
    return (on - set(d.get("off", []))) | {CORE}


def set_everywhere(name: str, on: bool) -> None:
    d = _toml(packs_file())
    ons, offs = set(d.get("on", [])), set(d.get("off", []))
    (ons.add if on else ons.discard)(name)
    (offs.discard if on else offs.add)(name)
    lines = ["# Packs switched on or off everywhere by `vishvakarma pack NAME on|off` (yours to edit).",
             f"on = [{', '.join(json.dumps(n) for n in sorted(ons))}]",
             f"off = [{', '.join(json.dumps(n) for n in sorted(offs))}]"]
    os.makedirs(config_dir(), exist_ok=True)
    tmp = packs_file() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, packs_file())
