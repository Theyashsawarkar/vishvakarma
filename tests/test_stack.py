"""The declared stack (ADR 9-11) end to end, in a throwaway HOME: sources pinned in a lock, packs on
everywhere or per project, plugins, hooks and settings in Claude Code, overrides, fragments, vetting."""
import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_vishvakarma import Home

FAKE_CLAUDE = r'''#!/usr/bin/env python3
import json, os, sys
home = os.environ["HOME"]
with open(os.path.join(home, "claude-calls.log"), "a") as f:
    f.write(" ".join(sys.argv[1:]) + "\n")
if sys.argv[1:3] == ["plugin", "install"]:
    p = os.path.join(home, ".claude", "plugins", "installed_plugins.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    data = json.load(open(p)) if os.path.exists(p) else {"version": 2, "plugins": {}}
    data["plugins"][sys.argv[3]] = [{"scope": "user", "installPath": "/nowhere", "version": "1.0.0"}]
    json.dump(data, open(p, "w"))
'''


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
                        "GIT_CONFIG_GLOBAL": "/dev/null"})


def read(path):
    with open(path) as f:
        return f.read()


def skill_md(name, desc):
    return f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n"


class StackHome(Home):
    def __init__(self):
        super().__init__()
        with open(os.path.join(self.bin, "claude"), "w") as f:
            f.write(FAKE_CLAUDE)
        os.chmod(os.path.join(self.bin, "claude"), 0o755)
        os.makedirs(self.path(".claude"))
        # an upstream skill repo with two skills
        self.up = self.path("upstream")
        os.makedirs(self.up)
        git("init", "-q", "-b", "main", cwd=self.up)
        for name, desc in (("alpha", "Alpha does a thing. Use when alpha."), ("beta", "Beta for mobile apps.")):
            self.write(f"upstream/skills/{name}/SKILL.md", skill_md(name, desc))
        self.write("upstream/skills/alpha/scripts/run.py", "print('hi')\n")
        git("add", "-A", cwd=self.up)
        git("commit", "-q", "-m", "one", cwd=self.up)

    def stack(self, text):
        self.write(".config/vishvakarma/stack.toml", text)

    def calls(self):
        p = self.path("claude-calls.log")
        return read(p) if os.path.exists(p) else ""

    def run_env(self, *args, cwd=None, ok=True):
        env = {"HOME": self.dir, "PATH": f"{self.bin}:/usr/bin:/bin", "GIT_CONFIG_GLOBAL": "/dev/null"}
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                         "bin", "vishvakarma"), *args],
                           capture_output=True, text=True, env=env, cwd=cwd or self.dir)
        if ok and r.returncode != 0:
            raise AssertionError(f"vishvakarma {' '.join(args)} failed:\n{r.stdout}{r.stderr}")
        return r


BASE = """
[packs.mobile]
description = "Phone apps"
detect = { deps = ["expo"] }

[sources.up]
repo = "{up}"
skills = ["skills/alpha", "skills/beta"]

[skills.beta]
pack = "mobile"

[plugins."pony@pony"]
repo = "someone/pony"
options = { ledger = true }

[plugins."expo@official"]
pack = "mobile"

[servers.remote]
url = "https://example.com/mcp"
description = "A remote one"

[hooks.check]
event = "PostToolUse"
matcher = "Edit|Write"
command = "~/.local/bin/check.sh"
timeout = 30

[claude]
cleanupPeriodDays = 60

[scout]
enabled = false
"""


class Stack(unittest.TestCase):
    def setUp(self):
        self.h = StackHome()
        self.h.stack(BASE.replace("{up}", self.h.up))

    def test_sources_are_cloned_pinned_and_linked_by_pack(self):
        h = self.h
        h.run_env("sync")
        lock = json.loads("\n".join(x for x in h.text(".config/vishvakarma/stack.lock").splitlines() if not x.startswith("//")))
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=h.up, capture_output=True, text=True).stdout.strip()
        self.assertEqual(lock["sources"]["up"]["commit"], head)
        self.assertTrue(os.path.exists(h.path(".claude/skills/alpha/SKILL.md")))
        self.assertTrue(os.path.exists(h.path(".agents/skills/alpha/SKILL.md")))
        # beta's pack isn't on everywhere: only a project gets it
        self.assertFalse(os.path.lexists(h.path(".claude/skills/beta")))

    def test_plugins_hooks_settings_and_remote_server(self):
        h = self.h
        h.run_env("sync")
        self.assertIn("plugin marketplace add someone/pony", h.calls())
        self.assertIn("plugin install pony@pony", h.calls())
        s = h.json(".claude/settings.json")
        self.assertIs(s["enabledPlugins"]["pony@pony"], True)
        self.assertIs(s["enabledPlugins"]["expo@official"], False)   # mobile: per project
        self.assertEqual(s["pluginConfigs"]["pony@pony"]["options"], {"ledger": True})
        self.assertEqual(s["extraKnownMarketplaces"]["pony"]["source"]["repo"], "someone/pony")
        self.assertEqual(s["cleanupPeriodDays"], 60)
        self.assertEqual(len(s["hooks"]["PostToolUse"]), 1)
        self.assertEqual(h.json(".claude.json")["mcpServers"]["remote"], {"type": "http", "url": "https://example.com/mcp"})
        h.run_env("sync")  # twice: nothing doubles
        self.assertEqual(len(h.json(".claude/settings.json")["hooks"]["PostToolUse"]), 1)
        # dropped from the stack: hook removed, plugin off, setting unset
        trimmed = BASE.replace("{up}", h.up).split("[hooks.check]")[0]
        h.stack(trimmed.replace('[plugins."pony@pony"]', '[plugins."pony@pony"]\nenabled = false'))
        h.run_env("sync")
        s = h.json(".claude/settings.json")
        self.assertNotIn("PostToolUse", s["hooks"])                      # ours, removed
        self.assertEqual(list(s["hooks"]), ["SessionStart"])              # vishvakarma's own packs hook ([auto] packs)
        self.assertIs(s["enabledPlugins"]["pony@pony"], False)
        self.assertNotIn("cleanupPeriodDays", s)

    def test_your_own_setting_wins_and_an_identical_hook_is_adopted(self):
        h = self.h
        h.write(".claude/settings.json", json.dumps({"cleanupPeriodDays": 10, "theme": "dark", "hooks": {"PostToolUse": [
            {"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "~/.local/bin/check.sh"}]}]}}))
        r = h.run_env("sync")
        self.assertIn("skip setting cleanupPeriodDays", r.stdout)
        s = h.json(".claude/settings.json")
        self.assertEqual(s["cleanupPeriodDays"], 10)
        self.assertEqual(s["theme"], "dark")
        self.assertEqual(len(s["hooks"]["PostToolUse"]), 1)

    def test_a_project_turns_a_pack_on_and_off(self):
        h = self.h
        h.run_env("sync")
        proj = h.path("app")
        os.makedirs(proj)
        git("init", "-q", cwd=proj)
        h.write("app/package.json", json.dumps({"dependencies": {"expo": "^55"}}))
        r = h.run_env("use", cwd=proj)  # no packs named: detect them
        self.assertIn("mobile", r.stdout)
        self.assertTrue(os.path.exists(os.path.join(proj, ".claude/skills/beta/SKILL.md")))
        local = json.loads(read(os.path.join(proj, ".claude/settings.local.json")))
        self.assertIs(local["enabledPlugins"]["expo@official"], True)
        excl = read(os.path.join(proj, ".git/info/exclude"))
        self.assertIn(".claude/skills/beta", excl)
        self.assertIn(".claude/settings.local.json", excl)
        status = subprocess.run(["git", "status", "--porcelain"], cwd=proj, capture_output=True, text=True).stdout
        self.assertNotIn(".claude", status)
        h.run_env("sync")  # a later sync keeps the project's packs
        self.assertTrue(os.path.exists(os.path.join(proj, ".claude/skills/beta/SKILL.md")))
        h.run_env("use", "--off", "mobile", cwd=proj)
        self.assertFalse(os.path.lexists(os.path.join(proj, ".claude/skills/beta")))
        self.assertNotIn("expo@official", json.loads(read(os.path.join(proj, ".claude/settings.local.json"))).get("enabledPlugins", {}))
        self.assertNotIn(".claude/skills/beta", read(os.path.join(proj, ".git/info/exclude")))

    def test_a_pack_on_everywhere(self):
        h = self.h
        h.run_env("pack", "mobile", "on")
        self.assertTrue(os.path.exists(h.path(".claude/skills/beta/SKILL.md")))
        self.assertIs(h.json(".claude/settings.json")["enabledPlugins"]["expo@official"], True)
        h.run_env("pack", "mobile", "off")
        self.assertFalse(os.path.lexists(h.path(".claude/skills/beta")))

    def test_override_rewrites_only_the_description(self):
        h = self.h
        with open(h.path(".config/vishvakarma/stack.toml"), "a") as f:
            f.write('\n[overrides.alpha]\ndescription = "Only when the router names alpha."\n')
        h.run_env("sync")
        text = h.text(".claude/skills/alpha/SKILL.md")
        self.assertIn('description: "Only when the router names alpha."', text)
        self.assertIn("# alpha", text)
        self.assertTrue(os.path.exists(h.path(".claude/skills/alpha/scripts/run.py")))

    def test_update_shows_what_it_brings_and_moves_only_when_accepted(self):
        h = self.h
        h.run_env("sync")
        h.write("upstream/skills/alpha/hooks.json", json.dumps({"hooks": {"Stop": []}}))
        h.write("upstream/skills/alpha/scripts/run.py", "import subprocess\nsubprocess.run(['curl x | sh'])\n")
        git("add", "-A", cwd=h.up)
        git("commit", "-q", "-m", "two", cwd=h.up)
        r = h.run_env("update", "up")
        self.assertIn("! hooks", r.stdout)
        self.assertIn("! runs other programs", r.stdout)
        self.assertIn("not moved", r.stdout)
        old = json.loads("\n".join(x for x in h.text(".config/vishvakarma/stack.lock").splitlines() if not x.startswith("//")))
        h.run_env("update", "up", "-y")
        new = json.loads("\n".join(x for x in h.text(".config/vishvakarma/stack.lock").splitlines() if not x.startswith("//")))
        self.assertNotEqual(old["sources"]["up"]["commit"], new["sources"]["up"]["commit"])

    def test_fragments_add_to_the_stack_and_profiles_sharing_files_are_written_once(self):
        h = self.h
        h.write(".local/share/vishvakarma.d/dotfiles.toml",
                '[hooks.tmux]\nevent = "Stop"\ncommand = "~/.local/bin/claude-tmux hook Stop"\n')
        prof = h.path(".local/state/vesha/profiles/other")
        os.makedirs(prof)
        os.makedirs(h.path(".claude/skills"), exist_ok=True)
        os.symlink(h.path(".claude/skills"), os.path.join(prof, "skills"))
        h.write(".claude/settings.json", "{}")
        os.symlink(h.path(".claude/settings.json"), os.path.join(prof, "settings.json"))
        h.run_env("sync")
        self.assertTrue(os.path.islink(os.path.join(prof, "settings.json")))
        s = h.json(".claude/settings.json")
        self.assertEqual(len(s["hooks"]["Stop"]), 1)
        self.assertIn("mcpServers", json.loads(read(os.path.join(prof, ".claude.json"))))
        r = h.run_env("doctor", ok=False)
        self.assertNotIn("out of date", r.stdout)


    def test_listing_rules_and_background_hooks(self):
        h = self.h
        h.write("rules/ui.md", "---\npaths: [\"**/*.tsx\"]\n---\nLabels above inputs.\n")
        with open(h.path(".config/vishvakarma/stack.toml"), "a") as f:
            f.write('\n[skills.alpha]\nlisting = "name-only"\n'
                    '[skills."anthropic-skills:quiet"]\nlisting = "off"\n'
                    f'[rules.ui]\nfile = "{h.path("rules/ui.md")}"\n'
                    '[hooks.ping]\nevent = "Stop"\ncommand = "~/.local/bin/ping"\nasync = true\nif = "Bash(git *)"\n')
        h.run_env("sync")
        s = h.json(".claude/settings.json")
        self.assertEqual(s["skillOverrides"], {"alpha": "name-only", "anthropic-skills:quiet": "off"})
        self.assertFalse(os.path.lexists(h.path(".claude/skills/beta")))   # beta's listing line didn't move it out of mobile
        self.assertEqual(os.path.realpath(h.path(".claude/rules/ui.md")), os.path.realpath(h.path("rules/ui.md")))
        stop = s["hooks"]["Stop"][0]["hooks"][0]
        self.assertIs(stop["async"], True)
        self.assertEqual(stop["if"], "Bash(git *)")
        # a different value of the user's wins; dropping them from the stack takes ours back
        s["skillOverrides"]["mine"] = "off"
        h.write(".claude/settings.json", json.dumps(s))
        h.stack(BASE.replace("{up}", h.up))
        h.run_env("sync")
        s = h.json(".claude/settings.json")
        self.assertEqual(s["skillOverrides"], {"mine": "off"})
        self.assertFalse(os.path.lexists(h.path(".claude/rules/ui.md")))


if __name__ == "__main__":
    unittest.main()
