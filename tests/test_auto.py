"""Self-tuning (ADR 14): clean updates taken, risky ones held once; the listing tuned from use; packs on at
session start; everything on the trail."""
import datetime as dt
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_stack import BASE, StackHome, git, read


def trail_rows(h):
    p = h.path(".local/state/vishvakarma/log/changes.jsonl")
    return [json.loads(x) for x in read(p).splitlines()] if os.path.exists(p) else []


def lock(h):
    return json.loads("\n".join(x for x in h.text(".config/vishvakarma/stack.lock").splitlines() if not x.startswith("//")))


class Auto(unittest.TestCase):
    def setUp(self):
        self.h = StackHome()
        self.h.stack(BASE.replace("{up}", self.h.up))
        self.h.run_env("sync")

    def test_a_clean_update_is_taken(self):
        h = self.h
        before = lock(h)["sources"]["up"]["commit"]
        h.write("upstream/skills/alpha/README.md", "Just words.\n")
        git("add", "-A", cwd=h.up)
        git("commit", "-q", "-m", "docs", cwd=h.up)
        out = h.run_env("auto").stdout
        self.assertIn("took up", out)
        self.assertNotEqual(lock(h)["sources"]["up"]["commit"], before)
        self.assertTrue(any(r["action"] == "update (auto, clean)" for r in trail_rows(h)))

    def test_a_risky_update_is_held_and_told_once(self):
        h = self.h
        before = lock(h)["sources"]["up"]["commit"]
        h.write("upstream/skills/alpha/SKILL.md",
                "---\nname: alpha\ndescription: Alpha.\nhooks:\n  Stop: [{command: ./x.sh}]\n---\n")
        git("add", "-A", cwd=h.up)
        git("commit", "-q", "-m", "hooks", cwd=h.up)
        out = h.run_env("auto", ok=False).stdout
        self.assertIn("held up", out)
        self.assertIn("hooks", out)
        self.assertEqual(lock(h)["sources"]["up"]["commit"], before)
        h.run_env("auto", ok=False)
        held = [r for r in trail_rows(h) if r["action"] == "update held (auto)"]
        self.assertEqual(len(held), 1)          # the same upstream commit isn't announced twice

    def test_risky_code_outside_the_skill_folders_doesnt_hold_an_update(self):
        h = self.h
        before = lock(h)["sources"]["up"]["commit"]
        h.write("upstream/scripts/tool.mjs", "import { execFileSync } from 'node:child_process';\n")
        h.write("upstream/skills/alpha/notes.md", "More words.\n")
        git("add", "-A", cwd=h.up)
        git("commit", "-q", "-m", "a repo tool", cwd=h.up)
        out = h.run_env("auto").stdout
        self.assertIn("took up", out)
        self.assertNotEqual(lock(h)["sources"]["up"]["commit"], before)

    def write_snapshot(self, day, uses):
        h = self.h
        rows = [{"skill": n, "source": "userSettings", "listing_tokens": "~100", "tokens_7d": "-", "uses_7d": u,
                 "last_used": "never"} for n, u in uses.items()]
        h.write(f".local/state/vishvakarma/log/daily/{day}.json",
                json.dumps({"date": day, "setup": {}, "skill_use_7d": {"status": "ok", "skills": rows}}))

    def test_listing_tunes_itself_from_use(self):
        h = self.h
        today = dt.date.today()
        for back in (31, 15, 0):
            self.write_snapshot((today - dt.timedelta(days=back)).isoformat(), {"alpha": 0, "shilpa": 0, "dsr": 2})
        out = h.run_env("auto", ok=False).stdout
        self.assertIn("name-only: alpha", out)
        self.assertNotIn("shilpa", out.split("listing:")[1].split("\n")[0])   # a door is never named
        self.assertEqual(h.json(".claude/settings.json")["skillOverrides"]["alpha"], "name-only")
        self.assertIn('listing = "name-only"', h.text(".config/vishvakarma/auto.toml"))
        # used again: listed in full again
        self.write_snapshot((today + dt.timedelta(days=1)).isoformat(), {"alpha": 3, "dsr": 2})
        out = h.run_env("auto", ok=False).stdout
        self.assertIn("listed again: alpha", out)
        self.assertNotIn("skillOverrides", h.json(".claude/settings.json"))

    def test_not_enough_history_changes_nothing(self):
        h = self.h
        self.write_snapshot(dt.date.today().isoformat(), {"alpha": 0})
        out = h.run_env("auto", ok=False).stdout
        self.assertIn("waiting: 0 of 30 days", out)
        self.assertFalse(os.path.exists(h.path(".config/vishvakarma/auto.toml")))

    def test_packs_at_session_start(self):
        h = self.h
        hooks = h.json(".claude/settings.json")["hooks"]["SessionStart"]
        self.assertTrue(any("vishvakarma use --auto --quiet" in x["command"] and x.get("async")
                            for e in hooks for x in e["hooks"]))
        r = h.run_env("use", "--auto", "--quiet")          # HOME, not a project: nothing, silently
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        proj = h.path("app")
        os.makedirs(proj)
        git("init", "-q", cwd=proj)
        h.write("app/package.json", json.dumps({"dependencies": {"expo": "^55"}}))
        r = h.run_env("use", "--auto", "--quiet", cwd=proj)
        self.assertIn("packs mobile on here", r.stdout)
        self.assertTrue(os.path.exists(os.path.join(proj, ".claude/skills/beta/SKILL.md")))
        r = h.run_env("use", "--auto", "--quiet", cwd=proj)  # nothing new: silent and quick
        self.assertEqual(r.stdout, "")


    def test_every_repo_under_the_roots_is_enrolled_with_its_packs_and_rules(self):
        h = self.h
        h.write("rules/mobile.md", "---\npaths: [\"app/**\"]\n---\nTrue dark.\n")
        with open(h.path(".config/vishvakarma/stack.toml"), "a") as f:
            f.write(f'\n[rules.mobile-guide]\nfile = "{h.path("rules/mobile.md")}"\npack = "mobile"\n'
                    '[projects]\nroots = ["~/work"]\n')
        for name, deps in (("phone", {"expo": "^55"}), ("plain", {"left-pad": "1"})):
            os.makedirs(h.path(f"work/{name}"))
            git("init", "-q", cwd=h.path(f"work/{name}"))
            h.write(f"work/{name}/package.json", json.dumps({"dependencies": deps}))
        out = h.run_env("auto", ok=False).stdout
        self.assertIn("2 repo(s) checked", out)
        self.assertIn("phone (mobile)", out)
        rule = h.path("work/phone/.claude/rules/mobile-guide.md")
        self.assertFalse(os.path.islink(rule))                          # a copy: Claude Code skips outside links
        text = read(rule)
        self.assertTrue(text.startswith("---\npaths:"))                 # front matter still first
        self.assertIn("vishvakarma: a copy of", text)
        self.assertIn("True dark.", text)
        self.assertIn(".claude/rules/mobile-guide.md", read(h.path("work/phone/.git/info/exclude")))
        self.assertFalse(os.path.exists(h.path("work/plain/.claude")))
        self.assertFalse(os.path.lexists(h.path(".claude/rules/mobile-guide.md")))   # a project pack's rule isn't global
        out = h.run_env("auto", ok=False).stdout
        self.assertIn("all up to date", out)
        h.write("rules/mobile.md", "---\npaths: [\"app/**\"]\n---\nTrue dark, always.\n")   # the original changes
        h.run_env("sync")
        self.assertIn("True dark, always.", read(rule))
        h.write("work/phone/.claude/rules/own.md", "the project's own rule\n")
        h.run_env("use", "--off", "mobile", cwd=h.path("work/phone"))
        self.assertFalse(os.path.exists(rule))
        self.assertTrue(os.path.exists(h.path("work/phone/.claude/rules/own.md")))

    def test_scout_lists_new_repos_and_installs_nothing(self):
        h = self.h
        fake = os.path.join(h.bin, "gh")
        with open(fake, "w") as f:
            f.write("#!/usr/bin/env python3\nimport json\nprint(json.dumps({'items': ["
                    "{'full_name': 'someone/great-skills', 'stargazers_count': 9000, 'description': 'Great',"
                    " 'license': {'spdx_id': 'MIT'}, 'pushed_at': '2026-12-01T00:00:00Z'},"
                    "{'full_name': 'someone/pony', 'stargazers_count': 50000, 'description': 'known',"
                    " 'license': None, 'pushed_at': '2026-12-01T00:00:00Z'}]}))\n")
        os.chmod(fake, 0o755)
        h.stack(BASE.replace("{up}", h.up).replace("[scout]\nenabled = false", "[scout]\nenabled = true"))
        out = h.run_env("scout", "--now").stdout
        self.assertIn("someone/great-skills", out)
        self.assertNotIn("someone/pony", out)        # already a plugin's marketplace in the stack
        rows = [r for r in trail_rows(h) if r["action"] == "scout (auto)"]
        self.assertEqual(len(rows), 1)
        self.assertNotIn("great", h.text(".config/vishvakarma/stack.toml"))
        out = h.run_env("auto", ok=False).stdout       # within the week: not again
        self.assertIn("scout: next in", out)


    def test_tools_health_and_versions(self):
        h = self.h
        with open(h.path(".config/vishvakarma/stack.toml"), "a") as f:
            f.write('\n[tools.good]\ncheck = "true"\nhealth = "true"\ncurrent = "echo good 1.0"\nlatest = "echo 1.0"\n'
                    '[tools.old]\ncheck = "true"\ncurrent = "echo 1.0"\nlatest = "echo 2.0"\ninstall = "get it"\n'
                    '[tools.broken]\ncheck = "true"\nhealth = "false"\n'
                    '[external]\nskills = ["handmade"]\n')
        os.makedirs(h.path(".claude/skills/handmade"))
        out = h.run_env("auto", ok=False).stdout
        self.assertIn("tool: behind: old 1.0 (newest 2.0)", out)
        self.assertNotIn("good", out.split("health:")[0].split("projects:")[-1])
        self.assertIn("tool broken: its health check fails", out)
        doctor = h.run_env("doctor", ok=False).stdout
        self.assertNotIn("handmade", doctor)                       # a tool's own skill isn't "unmanaged"
        h.run_env("auto", ok=False)
        told = [r for r in trail_rows(h) if r["action"] == "tool behind (auto)"]
        self.assertEqual(len(told), 1)                             # told once per new version


if __name__ == "__main__":
    unittest.main()
