"""agni-pariksha's ledger: findings keep their ids, GREEN with findings is red, the gate wants HEAD."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "agni-pariksha", "scripts"))

import ledger  # noqa: E402


def sh(cwd, *args):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


class Ledger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = os.path.join(self.tmp.name, "app")
        os.makedirs(self.repo)
        sh(self.repo, "git", "init", "-q")
        sh(self.repo, "git", "-c", "user.name=t", "-c", "user.email=t@example.com",
           "commit", "-q", "--allow-empty", "-m", "one")
        os.environ["AGNI_LEDGER"] = os.path.join(self.tmp.name, "ledger.json")

    def tearDown(self):
        os.environ.pop("AGNI_LEDGER", None)
        self.tmp.cleanup()

    def run_(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = ledger.main(["--target", self.repo, *args])
        return code, out.getvalue()

    def reply(self, verdict, *findings, commit=None):
        path = os.path.join(self.tmp.name, "r.json")
        body = json.dumps({"verdict": verdict, "findings": list(findings), **({"commit": commit} if commit else {})})
        with open(path, "w") as f:
            f.write("Here is my review.\n```json\n" + body + "\n```\n")
        return path

    def commit(self):
        sh(self.repo, "git", "-c", "user.name=t", "-c", "user.email=t@example.com",
           "commit", "-q", "--allow-empty", "-m", "fix")

    def test_parse_reply_takes_the_last_verdict_object(self):
        text = 'notes {"a": 1} then\n{"verdict": "red", "findings": []}\n'
        self.assertEqual(ledger.parse_reply(text)["verdict"], "red")
        with self.assertRaises(ValueError):
            ledger.parse_reply("no json here")

    def test_green_with_a_minor_is_red_but_nits_may_stay(self):
        self.run_("init", "--lenses", "ui")
        _, out = self.run_("record", "--agent", "ui", "--round", "1", "--file",
                           self.reply("green", {"severity": "minor", "title": "Bad label", "where": "a.py:1"}))
        self.assertIn("RED", out)
        _, out = self.run_("record", "--agent", "ui", "--round", "2", "--file",
                           self.reply("green", {"severity": "nit", "title": "Spacing", "where": "b.py:2"}))
        self.assertIn("GREEN", out)

    def test_same_finding_keeps_its_id_and_comes_back_after_a_fix(self):
        self.run_("init", "--lenses", "code")
        f = {"severity": "major", "title": "Race in save()", "where": "db.py:10"}
        self.run_("record", "--agent", "code", "--round", "1", "--file", self.reply("red", f))
        led = ledger.load(self.repo)
        (fid,) = led["findings"]
        self.run_("resolve", fid, "--status", "fixed")
        _, out = self.run_("record", "--agent", "code", "--round", "2", "--file",
                           self.reply("red", dict(f, title="race in SAVE()")))
        self.assertIn("1 came back", out)
        self.assertEqual(ledger.load(self.repo)["findings"][fid]["reopened"], 1)

    def test_rejection_needs_a_reason_and_reaches_the_brief(self):
        self.run_("init", "--lenses", "ui")
        self.run_("record", "--agent", "ui", "--round", "1", "--file",
                  self.reply("red", {"severity": "major", "title": "Use tabs", "where": "panel"}))
        (fid,) = ledger.load(self.repo)["findings"]
        code, _ = self.run_("resolve", fid, "--status", "rejected")
        self.assertEqual(code, 2)
        self.run_("resolve", fid, "--status", "wontfix", "--note", "the user chose this design")
        self.run_("decide", "Home is the dashboard grid (user's choice)")
        _, out = self.run_("brief", "ui")
        self.assertIn("the user chose this design", out)
        self.assertIn("dashboard grid", out)

    def test_gate_wants_everyone_green_on_head(self):
        self.run_("init", "--lenses", "ui,code")
        code, out = self.run_("gate")
        self.assertEqual(code, 1)
        self.assertIn("no verdict yet", out)
        for agent in ("ui", "code", "tester"):
            self.run_("record", "--agent", agent, "--round", "1", "--file", self.reply("green"))
        code, out = self.run_("gate")
        self.assertEqual(code, 0, out)
        self.commit()  # a fix after the verdicts: they no longer count
        code, out = self.run_("gate")
        self.assertEqual(code, 1)
        self.assertIn("not HEAD", out)

    def test_gate_refuses_a_dirty_tree(self):
        self.run_("init", "--lenses", "code")
        for agent in ("code", "tester"):
            self.run_("record", "--agent", agent, "--round", "1", "--file", self.reply("green"))
        with open(os.path.join(self.repo, "new.txt"), "w") as f:
            f.write("x")
        code, out = self.run_("gate")
        self.assertEqual(code, 1)
        self.assertIn("uncommitted", out)


if __name__ == "__main__":
    unittest.main()
