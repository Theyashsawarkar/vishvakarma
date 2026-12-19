"""What vishvakarma hands to agents: skills (folders with a SKILL.md) and MCP
servers (mcp.toml). Both come from the repo and from the user's own config
folder; the user's win on a name clash, and `enabled = false` drops one.
"""
import os
import re
import shutil
import tomllib
from dataclasses import dataclass, field

HOME = os.path.expanduser("~")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def config_dir() -> str:
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config"), "vishvakarma")


def state_dir() -> str:
    return os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.join(HOME, ".local", "state"), "vishvakarma")


def move_former() -> None:
    """vishvakarma was called kaushal up to v0.2: your skills and settings move
    to the new name the first time the command runs. Only the command calls it."""
    for path in (config_dir(), state_dir()):
        old = os.path.join(os.path.dirname(path), "kaushal")
        if not os.path.exists(path) and os.path.isdir(old) and not os.path.islink(old):
            os.rename(old, path)


def skill_roots() -> list[tuple[str, str]]:
    """(origin, folder) pairs, later ones overriding earlier ones."""
    return [("vayu", os.path.join(REPO, "skills")), ("yours", os.path.join(config_dir(), "skills"))]


NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


@dataclass
class Skill:
    name: str
    description: str
    path: str  # the folder
    origin: str
    problems: list[str] = field(default_factory=list)
    pack: str = "core"

    @property
    def file(self) -> str:
        return os.path.join(self.path, "SKILL.md")


def frontmatter(text: str) -> dict[str, str]:
    """The `key: value` lines between the leading `---` lines (folded `>` values joined)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    out: dict[str, str] = {}
    key = None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m and not line.startswith((" ", "\t")):
            key, value = m.group(1), m.group(2).strip()
            out[key] = "" if value in (">", "|", ">-", "|-") else value.strip("'\"")
        elif key and line.strip():
            out[key] = (out[key] + " " + line.strip()).strip()
    return out


def load_skill(origin: str, folder: str) -> Skill:
    name = os.path.basename(folder)
    try:
        with open(os.path.join(folder, "SKILL.md"), encoding="utf-8") as f:
            meta = frontmatter(f.read())
    except OSError:
        return Skill(name, "", folder, origin, ["no SKILL.md"])
    s = Skill(meta.get("name", ""), meta.get("description", ""), folder, origin)
    if not s.name:
        s.name, s.problems = name, ["SKILL.md has no `name`"]
    elif s.name != name and origin != "stack":
        # A source's folder is upstream's to name; it's linked under the skill's own name.
        s.problems.append(f"`name: {s.name}` differs from its folder {name}/")
    if not NAME_RE.match(s.name):
        s.problems.append("name must be lowercase letters, digits and dashes")
    if not s.description:
        s.problems.append("SKILL.md has no `description` (agents choose skills by it)")
    elif len(s.description) > 1024:
        s.problems.append("description is over 1024 characters")
    return s


def skill_folders() -> list[tuple[str, str]]:
    """(origin, folder) for every skill: Vayu's, then the stack's sources, then yours (later ones win)."""
    from . import stack as st  # stack imports store
    out: list[tuple[str, str]] = []
    roots = skill_roots()
    for origin, root in roots[:1]:
        out += [(origin, os.path.join(root, e)) for e in sorted(os.listdir(root))] if os.path.isdir(root) else []
    try:
        for src in st.load().sources:
            for sub in src.skills:
                out.append(("stack", os.path.normpath(os.path.join(src.dir, sub))))
    except ValueError:
        pass
    for origin, root in roots[1:]:
        out += [(origin, os.path.join(root, e)) for e in sorted(os.listdir(root))] if os.path.isdir(root) else []
    return out


def skills(dry: bool = True) -> list[Skill]:
    """Every skill, with its pack and any description override from the stack applied.
    `dry=False` writes the override folders (sync does; listing doesn't)."""
    from . import stack as st
    try:
        stk = st.load()
    except ValueError:
        stk = None
    found: dict[str, Skill] = {}
    for origin, folder in skill_folders():
        if os.path.basename(folder).startswith(".") or not os.path.isdir(folder):
            continue
        s = load_skill(origin, folder)
        if origin == "stack" and not os.path.exists(s.file):
            continue  # not cloned yet: sync clones it
        found[s.name] = s
    for s in found.values():
        if stk is None:
            continue
        s.pack = stk.skill_packs.get(s.name) or stk.skill_packs.get(os.path.basename(s.path)) or "core"
        if s.name in stk.overrides and not s.problems:
            s.path = st.overridden(s.name, s.path, stk.overrides[s.name], dry)
            s.description = stk.overrides[s.name]
    return sorted(found.values(), key=lambda s: s.name)


@dataclass
class Server:
    name: str
    command: str
    args: list[str]
    env: dict[str, str]
    description: str
    origin: str
    url: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    pack: str = "core"

    def for_agent(self, agent: str) -> tuple[str, list[str], dict[str, str]]:
        """Command, args and env with `{agent}` filled in (ekatva labels its log with it)."""
        fill = lambda v: v.replace("{agent}", agent)
        return self.command, [fill(a) for a in self.args], {k: fill(v) for k, v in self.env.items()}

    def installed(self) -> bool:
        return bool(self.url) or which(self.command) is not None


def which(cmd: str) -> str | None:
    """Like shutil.which, with ~/.local/bin always looked in (a login unit's PATH lacks it)."""
    path = os.environ.get("PATH", "")
    extra = os.path.join(HOME, ".local", "bin")
    if extra not in path.split(os.pathsep):
        path = extra + os.pathsep + path
    return shutil.which(cmd, path=path)


def _read_toml(path: str) -> dict:
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        return {}


def servers() -> list[Server]:
    from . import stack as st
    merged: dict[str, tuple[str, dict]] = {}
    layers = [("vayu", _read_toml(os.path.join(REPO, "mcp.toml")).get("servers") or {})]
    try:
        layers.append(("stack", st.load().servers))
    except ValueError:
        pass
    layers.append(("yours", _read_toml(os.path.join(config_dir(), "mcp.toml")).get("servers") or {}))
    for origin, table in layers:
        for name, spec in table.items():
            base = merged.get(name, (origin, {}))[1]
            merged[name] = (origin, {**base, **spec})
    out = []
    for name, (origin, spec) in sorted(merged.items()):
        if spec.get("enabled", True) is False or not (spec.get("command") or spec.get("url")):
            continue
        out.append(Server(name, spec.get("command", ""), [str(a) for a in spec.get("args", [])],
                          {str(k): str(v) for k, v in (spec.get("env") or {}).items()},
                          spec.get("description", ""), origin, spec.get("url", ""),
                          {str(k): str(v) for k, v in (spec.get("headers") or {}).items()},
                          spec.get("pack", "core")))
    return out


# ------------------------------------------------------------------ off
# Skills and servers turned off for every agent (`vishvakarma off NAME`, x in
# the app): ~/.config/vishvakarma/off.toml, written by vishvakarma, yours to edit.

def off_file() -> str:
    return os.path.join(config_dir(), "off.toml")


def off() -> dict[str, set[str]]:
    data = _read_toml(off_file())
    return {k: {str(n) for n in data.get(k, [])} for k in ("skills", "servers")}


def set_off(kind: str, name: str, is_off: bool) -> None:
    """Turns a skill (kind "skills") or server ("servers") off or back on."""
    current = off()
    (current[kind].add if is_off else current[kind].discard)(name)
    lines = ["# Turned off for every agent: `vishvakarma on NAME` (or x in `vishvakarma ui`) turns one back on.",
             *(f"{k} = [{', '.join(json_str(n) for n in sorted(current[k]))}]" for k in ("skills", "servers"))]
    os.makedirs(config_dir(), exist_ok=True)
    tmp = off_file() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, off_file())


def json_str(s: str) -> str:
    import json
    return json.dumps(s)
