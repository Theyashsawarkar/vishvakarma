"""The trail (ADR 13): every change logged once, no-ops not at all; daily snapshots from ccusage and /skill-doctor;
stats and log read them back; --commit keeps them in git."""
import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_vishvakarma import ROOT, Home

sys.path.insert(0, ROOT)
from vishvakarma.trail import parse_skill_doctor

SKILL_DOCTOR = """Skills loaded this session

  skill                                                source                     context  7d tokens   uses  last used
  vega                                                 userSettings                  ~310          -     0×  never
  dsr                                                  userSettings                  ~180      18.8m    17×  2 days
  anthropic-skills:pdf                                 claude.ai sync                ~150          -     3×  38 days

29 skills loaded but never used.
"""

FAKE_CLAUDE = f'''#!/usr/bin/env python3
import sys
if sys.argv[1:] == ["-p", "/skill-doctor"]:
    print({SKILL_DOCTOR!r})
'''

FAKE_CCUSAGE = r'''#!/usr/bin/env python3
import json, sys
if sys.argv[1] == "daily":
    print(json.dumps({"daily": [{"period": "x", "modelBreakdowns": [{"modelName": "claude-opus-5-5", "cost": 12.5}]}],
                      "totals": {"totalCost": 12.5, "totalTokens": 1000, "inputTokens": 10, "outputTokens": 40,
                                 "cacheCreationTokens": 50, "cacheReadTokens": 900}}))
else:
    print(json.dumps({"session": [{"modelBreakdowns": [{"cost": 10}]}, {"modelBreakdowns": [{"cost": 2.5}]}]}))
'''

ENV_GIT = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_CONFIG_GLOBAL": "/dev/null"}


class TrailHome(Home):
    def __init__(self):
        super().__init__()
        for name, text in (("claude", FAKE_CLAUDE), ("ccusage", FAKE_CCUSAGE)):
            p = os.path.join(self.bin, name)
            with open(p, "w") as f:
                f.write(text)
            os.chmod(p, 0o755)
        os.makedirs(self.path(".claude"))

    def go(self, *args, ok=True):
        env = {"HOME": self.dir, "PATH": f"{self.bin}:/usr/bin:/bin", **ENV_GIT}
        r = subprocess.run([sys.executable, os.path.join(ROOT, "bin", "vishvakarma"), *args], capture_output=True,
                           text=True, env=env, cwd=self.dir, stdin=subprocess.DEVNULL)
        if ok and r.returncode != 0:
            raise AssertionError(f"vishvakarma {' '.join(args)} failed:\n{r.stdout}{r.stderr}")
        return r

    def changes(self):
        p = self.path(".local/state/vishvakarma/log/changes.jsonl")
        if not os.path.exists(p):
            return []
        with open(p) as f:
            return [json.loads(line) for line in f]


class Trail(unittest.TestCase):
    def test_a_sync_that_changes_is_logged_once_and_a_no_op_not_at_all(self):
        h = TrailHome()
        h.go("sync")
        rows = h.changes()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["action"], "sync")
        self.assertEqual(rows[0]["by"], "script")
        self.assertTrue(any("link skill" in c for v in rows[0]["changes"].values() for c in v))
        h.go("sync")
        self.assertEqual(len(h.changes()), 1)            # nothing changed: nothing written
        h.go("off", "dsr")
        rows = h.changes()
        self.assertEqual(rows[-1]["action"], "off dsr")
        out = h.go("log").stdout
        self.assertIn("off dsr", out)
        subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {ROOT!r})\nfrom vishvakarma import trail\n"
                        "trail.record('baseline', always=True, note='starts here', refs={'repo': ['v1']})"],
                       env={"HOME": h.dir, "PATH": "/usr/bin:/bin"}, check=True)
        out = h.go("log").stdout
        self.assertIn("starts here", out)
        self.assertIn("repo: v1", out)
        self.assertIn("unlink skill dsr", out)

    def test_snapshot_stats_and_commit(self):
        h = TrailHome()
        log = h.path(".config/vishvakarma/log")
        os.makedirs(h.path(".config/vishvakarma"))
        h.write(".config/vishvakarma/stack.toml", '[log]\ndir = "~/.config/vishvakarma/log"\n')
        subprocess.run(["git", "init", "-q", h.path(".config/vishvakarma")], check=True, env={**os.environ, **ENV_GIT})
        h.go("sync")
        out = h.go("snapshot", "--commit").stdout
        self.assertIn("$12.50", out)
        self.assertIn("committed", out)
        files = os.listdir(os.path.join(log, "daily"))
        self.assertEqual(len(files), 1)
        with open(os.path.join(log, "daily", files[0])) as f:
            snap = json.load(f)
        self.assertEqual(snap["spend"]["cost_usd"], 12.5)
        self.assertEqual(snap["spend"]["cache_read_share"], 0.9)
        self.assertEqual(snap["spend"]["sessions"], 2)
        self.assertEqual(snap["spend"]["top3_share"], 1.0)
        self.assertEqual(snap["skill_use_7d"]["never_used"], ["vega"])
        self.assertGreater(snap["setup"]["skills"]["everywhere"], 0)
        self.assertTrue(os.path.exists(os.path.join(log, "changes.jsonl")))
        stats = h.go("stats").stdout
        self.assertIn("12.50", stats)
        self.assertIn("90.0%", stats)
        self.assertIn("dsr 17×", stats)
        logged = subprocess.run(["git", "-C", h.path(".config/vishvakarma"), "log", "--oneline"], capture_output=True,
                                text=True).stdout
        self.assertIn("Trail: snapshot", logged)

    def test_parse_skill_doctor(self):
        rows = parse_skill_doctor(SKILL_DOCTOR)
        self.assertEqual([r["skill"] for r in rows], ["vega", "dsr", "anthropic-skills:pdf"])
        self.assertEqual(rows[1]["uses_7d"], 17)
        self.assertEqual(rows[2]["source"], "claude.ai sync")
        self.assertEqual(rows[0]["last_used"], "never")


if __name__ == "__main__":
    unittest.main()
