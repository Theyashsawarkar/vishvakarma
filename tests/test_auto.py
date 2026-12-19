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


if __name__ == "__main__":
    unittest.main()
