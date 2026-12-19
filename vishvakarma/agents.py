"""Each agent vishvakarma knows: where it keeps skills, MCP servers and global
instructions, and how to put ours there without touching anything else.

  Claude Code  skills linked into <config>/skills; servers in the profile's
               .claude.json (~/.claude.json for ~/.claude); every vesha
               profile too. Reads skills itself: no instructions block.
  Codex        skills linked into ~/.codex/skills; servers in a marked
               block of ~/.codex/config.toml; index in ~/.codex/AGENTS.md
  Gemini CLI   servers in ~/.gemini/settings.json; index in GEMINI.md
  opencode     servers in ~/.config/opencode/opencode.json; tools in its
               AGENTS.md (it reads skills from ~/.agents/skills itself)
  any agent    skills linked into ~/.agents/skills, the shared folder of the
               open Agent Skills convention

An agent counts when its command is on PATH or its folder exists. What
vishvakarma added is recorded (state.json), so a skill or server removed from
vishvakarma is removed from the agents too, and nothing of yours is touched.
"""
import glob
import json
import os
import re
import subprocess
import tomllib
from dataclasses import dataclass, field

from .store import HOME, Server, Skill, which

BEGIN = "<!-- >>> vishvakarma: written by `vishvakarma sync`; change the skills, not this block >>> -->"
END = "<!-- <<< vishvakarma <<< -->"
TOML_BEGIN = "# >>> vishvakarma: written by `vishvakarma sync` >>>"
TOML_END = "# <<< vishvakarma <<<"


# ------------------------------------------------------------------ files

def read_text(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def write_text(path: str, text: str) -> None:
    """Atomically, keeping the file's mode (0600 config files stay 0600), through a symlink (a vesha
    profile's settings.json links to ~/.claude's: replacing the link would split them)."""
    path = os.path.realpath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = os.stat(path).st_mode & 0o777 if os.path.exists(path) else 0o644
    tmp = f"{path}.vishvakarma-{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def read_json(path: str) -> dict:
    text = read_text(path)
    if not text.strip():
        return {}
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: not a JSON object")
    return data


def write_json(path: str, data: dict) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def replace_block(text: str, begin: str, end: str, body: str) -> str:
    """Puts `body` between the markers (appending them if absent); an empty body removes the block."""
    pat = re.compile(re.escape(begin) + r".*?" + re.escape(end) + r"\n?", re.S)
    block = f"{begin}\n{body.rstrip()}\n{end}\n" if body.strip() else ""
    if pat.search(text):
        out = pat.sub(lambda _: block, text, count=1)
        if not block:  # taken out: no blank lines left where it was
            out = out.rstrip("\n") + "\n" if out.strip() else ""
    elif block:
        out = (text.rstrip("\n") + "\n\n" if text.strip() else "") + block
    else:
        out = text
    return out


# ------------------------------------------------------------------ pieces

def index(skills: list[Skill], servers: list[Server]) -> str:
    """The instructions block for agents that don't read SKILL.md folders themselves."""
    if not skills and not servers:
        return ""
    lines = ["## Vayu: your tools and skills", ""]
    if servers:
        lines += ["Tools (MCP servers, connected in every session):", ""]
        lines += [f"- `{s.name}`: {s.description}" for s in servers]
        lines.append("")
    if skills:
        lines += ["Skills: step-by-step instructions for particular jobs. When a request matches one,",
                  "read its SKILL.md before doing anything else and follow it.", ""]
        lines += [f"- `{s.name}` ({s.file}): {s.description}" for s in skills]
    return "\n".join(lines)


def link_skills(skills_dir: str, skills: list[Skill], owned: list[str], dry: bool) -> tuple[list[str], list[str]]:
    """Links each skill into `skills_dir`; unlinks the ones vishvakarma added that are gone. (changes, now owned)"""
    changes, now = [], []
    want = {s.name: s.path for s in skills if not s.problems}
    for name, src in want.items():
        dst = os.path.join(skills_dir, name)
        if os.path.islink(dst):
            if os.path.realpath(dst) == os.path.realpath(src):
                now.append(name)
                continue
            if name not in owned:
                changes.append(f"skip skill {name}: {dst} is someone else's link")
                continue
        elif os.path.exists(dst):
            changes.append(f"skip skill {name}: {dst} is your own folder")
            continue
        changes.append(f"link skill {name}")
        now.append(name)
        if not dry:
            os.makedirs(skills_dir, exist_ok=True)
            if os.path.islink(dst):
                os.unlink(dst)
            os.symlink(src, dst)
    for name in owned:
        dst = os.path.join(skills_dir, name)
        if name not in want and os.path.islink(dst):
            changes.append(f"unlink skill {name}")
            if not dry:
                os.unlink(dst)
    return changes, now


def merge_servers(table: dict, wanted: dict[str, dict], owned: list[str]) -> tuple[list[str], list[str]]:
    """Sets `table[name]` for each wanted server, drops owned ones no longer wanted. (changes, now owned)"""
    changes, now = [], []
    for name, spec in wanted.items():
        if name in table and name not in owned and table[name] != spec:
            # Set up by the user (or another tool), differently: theirs wins.
            changes.append(f"skip server {name}: you have your own")
            continue
        now.append(name)
        if table.get(name) != spec:
            changes.append(f"{'update' if name in table else 'add'} server {name}")
            table[name] = spec
    for name in owned:
        if name not in wanted and name in table:
            changes.append(f"remove server {name}")
            del table[name]
    return changes, sorted(now)


# ------------------------------------------------------------------ the stack's Claude Code settings

@dataclass
class Context:
    """What a sync knows beyond skills and servers: the declared stack, the packs on everywhere, and the
    real paths already written this run (vesha profiles link ~/.claude's folders: write each once)."""
    stack: object = None
    everywhere: set = field(default_factory=lambda: {"core"})
    seen: set = field(default_factory=set)

    def first(self, path: str) -> bool:
        real = os.path.realpath(path)
        if real in self.seen:
            return False
        self.seen.add(real)
        return True


def run_claude(*args: str, config_dir: str | None = None) -> None:
    env = dict(os.environ)
    if config_dir:
        env["CLAUDE_CONFIG_DIR"] = config_dir
    r = subprocess.run([which("claude") or "claude", *args], capture_output=True, text=True, env=env, timeout=600)
    if r.returncode != 0:
        raise OSError(f"claude {' '.join(args)}: {(r.stderr or r.stdout).strip()[-300:]}")


def installed_plugins(config: str) -> set[str]:
    data = read_json(os.path.join(config, "plugins", "installed_plugins.json"))
    return set((data.get("plugins") or {}).keys())


def known_marketplaces(config: str) -> set[str]:
    return set(read_json(os.path.join(config, "plugins", "known_marketplaces.json")).keys())


def sync_plugins(config: str, settings: dict, ctx: Context, owned: list[str], dry: bool,
                 install: bool) -> tuple[list[str], list[str]]:
    """Each declared plugin installed, and enabled where its pack is on everywhere (off elsewhere: a
    project turns it on in its own settings). Plugins dropped from the stack are switched off. (changes, owned)"""
    changes, now = [], []
    enabled = settings.setdefault("enabledPlugins", {})
    markets = settings.setdefault("extraKnownMarketplaces", {})
    configs = settings.setdefault("pluginConfigs", {})
    have = installed_plugins(config)
    known = known_marketplaces(config)
    for p in ctx.stack.plugins:
        now.append(p.id)
        if p.repo and p.marketplace and markets.get(p.marketplace) != {"source": {"source": "github", "repo": p.repo}}:
            changes.append(f"declare marketplace {p.marketplace}")
            markets[p.marketplace] = {"source": {"source": "github", "repo": p.repo}}
        if p.id not in have:
            if not install:
                changes.append(f"skip plugin {p.id}: install it from {os.path.basename(config)} first")
                continue
            changes.append(f"install plugin {p.id}")
            if not dry:
                if p.marketplace and p.marketplace not in known and p.repo:
                    run_claude("plugin", "marketplace", "add", p.repo)
                run_claude("plugin", "install", p.id)
        want = p.pack in ctx.everywhere
        if enabled.get(p.id) is not want:
            changes.append(f"{'enable' if want else 'disable'} plugin {p.id}" + ("" if want else f" (pack {p.pack}: per project)"))
            enabled[p.id] = want
        if p.options:
            opts = configs.setdefault(p.id, {}).setdefault("options", {})
            for k, v in p.options.items():
                if opts.get(k) != v:
                    changes.append(f"set {p.id} option {k}")
                    opts[k] = v
    for gone in [i for i in owned if i not in now]:
        if enabled.get(gone):
            changes.append(f"disable plugin {gone} (no longer in the stack)")
            enabled[gone] = False
    for key in ("enabledPlugins", "extraKnownMarketplaces", "pluginConfigs"):
        if not settings[key]:
            del settings[key]
    return changes, now


def sync_hooks(settings: dict, ctx: Context, owned: list[str]) -> tuple[list[str], list[str]]:
    """Declared hooks in settings.json, each once; an identical one already there is adopted. (changes, owned)"""
    changes, now = [], []
    table = settings.setdefault("hooks", {})
    wanted = {f"{h.event} {h.command}": h for h in ctx.stack.hooks}
    for key, h in wanted.items():
        now.append(key)
        entries = table.setdefault(h.event, [])
        found = [e for e in entries if any(x.get("command") == h.command for x in e.get("hooks", []))]
        if found:
            if found[0] != h.entry() and key in owned:
                changes.append(f"update hook {h.name}")
                entries[entries.index(found[0])] = h.entry()
            continue
        changes.append(f"add hook {h.name} ({h.event})")
        entries.append(h.entry())
    for key in [k for k in owned if k not in wanted]:
        event, command = key.split(" ", 1)
        entries = table.get(event, [])
        keep = [e for e in entries if not any(x.get("command") == command for x in e.get("hooks", []))]
        if len(keep) != len(entries):
            changes.append(f"remove hook {command} ({event})")
            table[event] = keep
    for event in [e for e, v in table.items() if not v]:
        del table[event]
    if not table:
        del settings["hooks"]
    return changes, now


def sync_settings_keys(settings: dict, ctx: Context, owned: list[str]) -> tuple[list[str], list[str]]:
    """[claude] keys from the stack: set when absent, ours or already equal; a different value of yours wins."""
    changes, now = [], []
    for k, v in ctx.stack.claude.items():
        if k in settings and settings[k] != v and k not in owned:
            changes.append(f"skip setting {k}: settings.json has your own")
            continue
        now.append(k)
        if settings.get(k) != v:
            changes.append(f"set {k}")
            settings[k] = v
    for k in [k for k in owned if k not in ctx.stack.claude and k in settings]:
        changes.append(f"unset {k} (no longer in the stack)")
        del settings[k]
    return changes, now


def sync_listing(settings: dict, ctx: Context, owned: list[str]) -> tuple[list[str], list[str]]:
    """How each declared skill is listed (Claude Code's skillOverrides): name-only or off frees the listing
    budget for the skills that must trigger on their own. (changes, owned)"""
    changes, now = [], []
    table = settings.setdefault("skillOverrides", {})
    for name, state in ctx.stack.listing.items():
        if name in table and table[name] != state and name not in owned:
            changes.append(f"skip listing {name}: settings.json has your own")
            continue
        now.append(name)
        if table.get(name) != state:
            changes.append(f"list {name} as {state}")
            table[name] = state
    for name in [n for n in owned if n not in ctx.stack.listing and n in table]:
        changes.append(f"list {name} normally again")
        del table[name]
    if not table:
        del settings["skillOverrides"]
    return changes, now


def sync_rules(rules_dir: str, ctx: Context, owned: list[str], dry: bool) -> tuple[list[str], list[str]]:
    """Each declared rule linked into Claude Code's rules/ as NAME.md (its own `paths:` scopes it). (changes, owned)"""
    changes, now = [], []
    for name, src in ctx.stack.rules.items():
        if ctx.stack.rule_packs.get(name, "core") not in ctx.everywhere:
            continue   # a project's pack: linked into that project by `use`
        dst = os.path.join(rules_dir, f"{name}.md")
        if not os.path.exists(src):
            changes.append(f"skip rule {name}: {src} doesn't exist")
            continue
        now.append(name)
        if os.path.islink(dst) and os.path.realpath(dst) == os.path.realpath(src):
            continue
        if os.path.lexists(dst) and name not in owned:
            changes.append(f"skip rule {name}: {dst} is yours")
            now.remove(name)
            continue
        changes.append(f"link rule {name}")
        if not dry:
            os.makedirs(rules_dir, exist_ok=True)
            if os.path.lexists(dst):
                os.unlink(dst)
            os.symlink(src, dst)
    for name in [n for n in owned if n not in now]:
        dst = os.path.join(rules_dir, f"{name}.md")
        if os.path.islink(dst):
            changes.append(f"unlink rule {name}")
            if not dry:
                os.unlink(dst)
    return changes, now


# ------------------------------------------------------------------ agents

class Agent:
    key = ""
    label = ""
    command = ""
    home = ""

    def present(self) -> bool:
        return which(self.command) is not None or os.path.isdir(self.home)

    def targets(self) -> list[str]:
        """Places synced separately (Claude: one per profile)."""
        return [self.home]

    def sync(self, target: str, skills: list[Skill], servers: list[Server], owned: dict, dry: bool,
             ctx: Context | None = None) -> tuple[list[str], dict]:
        raise NotImplementedError

    def server_spec(self, s: Server) -> dict:
        if s.url:
            return {"url": s.url, **({"headers": s.headers} if s.headers else {})}
        cmd, args, env = s.for_agent(self.key)
        return {"command": cmd, "args": args, "env": env}


class Shared(Agent):
    """~/.agents/skills: the folder agents following the Agent Skills convention read."""

    key, label = "agents", "Shared skills"
    home = os.path.join(HOME, ".agents")

    def present(self) -> bool:
        return True

    def sync(self, target, skills, servers, owned, dry, ctx=None):
        changes, sk = link_skills(os.path.join(target, "skills"), skills, owned.get("skills", []), dry)
        return changes, {"skills": sk}


class Claude(Agent):
    key, label, command = "claude", "Claude Code", "claude"
    home = os.path.join(HOME, ".claude")

    def targets(self) -> list[str]:
        out = [self.home]
        env = os.environ.get("CLAUDE_CONFIG_DIR")
        if env and os.path.realpath(env) != os.path.realpath(self.home):
            out.append(env)
        # vesha keeps every other account in a profile of its own.
        out += sorted(p.rstrip("/") for p in glob.glob(os.path.join(HOME, ".local/state/vesha/profiles/*/")))
        return out

    def config_file(self, target: str) -> str:
        # The default profile keeps its settings beside the folder, not in it.
        return os.path.join(HOME, ".claude.json") if target == self.home else os.path.join(target, ".claude.json")

    def server_spec(self, s: Server) -> dict:
        return {"type": "http" if s.url else "stdio", **super().server_spec(s)}

    def sync(self, target, skills, servers, owned, dry, ctx=None):
        ctx = ctx or Context()
        skills_dir = os.path.join(target, "skills")
        if ctx.first(skills_dir):
            changes, sk = link_skills(skills_dir, skills, owned.get("skills", []), dry)
        else:  # the same folder as a profile already synced
            changes, sk = [], owned.get("skills", [])
        path = self.config_file(target)
        data = read_json(path)
        table = data.setdefault("mcpServers", {})
        more, mc = merge_servers(table, {s.name: self.server_spec(s) for s in servers}, owned.get("mcp", []))
        if more and not dry:
            write_json(path, data)
        out = {"skills": sk, "mcp": mc}
        settings_path = os.path.join(target, "settings.json")
        if ctx.stack is not None and ctx.first(settings_path):
            settings = read_json(settings_path)
            before = json.dumps(settings, sort_keys=True)
            pc, out["plugins"] = sync_plugins(target, settings, ctx, owned.get("plugins", []), dry,
                                              install=target == self.home)
            hc, out["hooks"] = sync_hooks(settings, ctx, owned.get("hooks", []))
            kc, out["settings"] = sync_settings_keys(settings, ctx, owned.get("settings", []))
            lc, out["listing"] = sync_listing(settings, ctx, owned.get("listing", []))
            more += pc + hc + kc + lc
            if json.dumps(settings, sort_keys=True) != before and not dry:
                write_json(settings_path, settings)
        else:
            for k in ("plugins", "hooks", "settings", "listing"):
                if owned.get(k):
                    out[k] = owned[k]
        rules_dir = os.path.join(target, "rules")
        if ctx.stack is not None and ctx.first(rules_dir):
            rc, out["rules"] = sync_rules(rules_dir, ctx, owned.get("rules", []), dry)
            more += rc
        elif owned.get("rules"):
            out["rules"] = owned["rules"]
        return changes + more, out


class Codex(Agent):
    key, label, command = "codex", "Codex", "codex"
    home = os.environ.get("CODEX_HOME") or os.path.join(HOME, ".codex")

    def sync(self, target, skills, servers, owned, dry, ctx=None):
        changes, sk = link_skills(os.path.join(target, "skills"), skills, owned.get("skills", []), dry)
        path = os.path.join(target, "config.toml")
        text = read_text(path)
        outside = tomllib.loads(replace_block(text, TOML_BEGIN, TOML_END, ""))
        theirs = set((outside.get("mcp_servers") or {}).keys())
        body = []
        for s in servers:
            if s.name in theirs:
                changes.append(f"skip server {s.name}: config.toml already has one")
                continue
            spec = self.server_spec(s)
            if s.url:
                body.append(f"[mcp_servers.{s.name}]\nurl = {json.dumps(s.url)}")
                continue
            body.append(f"[mcp_servers.{s.name}]\ncommand = {json.dumps(spec['command'])}\n"
                        f"args = [{', '.join(json.dumps(a) for a in spec['args'])}]")
            if spec["env"]:
                body[-1] += "\nenv = { " + ", ".join(f"{k} = {json.dumps(v)}" for k, v in spec["env"].items()) + " }"
        new = replace_block(text, TOML_BEGIN, TOML_END, "\n\n".join(body))
        tomllib.loads(new)  # never write a config Codex can't read
        if new != text:
            changes.append("write servers to config.toml")
            if not dry:
                write_text(path, new)
        changes += instructions(os.path.join(target, "AGENTS.md"), skills, servers, dry)
        return changes, {"skills": sk, "mcp": [s.name for s in servers if s.name not in theirs]}


class Gemini(Agent):
    key, label, command = "gemini", "Gemini CLI", "gemini"
    home = os.path.join(HOME, ".gemini")

    def server_spec(self, s: Server) -> dict:
        if s.url:
            return {"httpUrl": s.url, **({"headers": s.headers} if s.headers else {})}
        return super().server_spec(s)

    def sync(self, target, skills, servers, owned, dry, ctx=None):
        path = os.path.join(target, "settings.json")
        data = read_json(path)
        changes, mc = merge_servers(data.setdefault("mcpServers", {}),
                                    {s.name: self.server_spec(s) for s in servers}, owned.get("mcp", []))
        if changes and not dry:
            write_json(path, data)
        changes += instructions(os.path.join(target, "GEMINI.md"), skills, servers, dry)
        return changes, {"mcp": mc}


class OpenCode(Agent):
    key, label, command = "opencode", "opencode", "opencode"
    home = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config"), "opencode")

    def server_spec(self, s: Server) -> dict:
        if s.url:
            return {"type": "remote", "url": s.url, **({"headers": s.headers} if s.headers else {}), "enabled": True}
        cmd, args, env = s.for_agent(self.key)
        return {"type": "local", "command": [cmd, *args], "environment": env, "enabled": True}

    def sync(self, target, skills, servers, owned, dry, ctx=None):
        path = os.path.join(target, "opencode.json")
        data = read_json(path) or {"$schema": "https://opencode.ai/config.json"}
        changes, mc = merge_servers(data.setdefault("mcp", {}),
                                    {s.name: self.server_spec(s) for s in servers}, owned.get("mcp", []))
        if changes and not dry:
            write_json(path, data)
        # It finds the skills in ~/.agents/skills: list only the tools.
        changes += instructions(os.path.join(target, "AGENTS.md"), [], servers, dry)
        return changes, {"mcp": mc}


def instructions(path: str, skills: list[Skill], servers: list[Server], dry: bool) -> list[str]:
    text = read_text(path)
    new = replace_block(text, BEGIN, END, index([s for s in skills if not s.problems], servers))
    if new == text:
        return []
    if not dry:
        write_text(path, new)
    return [f"write the index to {os.path.basename(path)}"]


ALL: list[Agent] = [Shared(), Claude(), Codex(), Gemini(), OpenCode()]
