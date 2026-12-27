"""nikasha's gate: a pass belongs to one clean commit, budgets hold against the last release."""
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "nikasha", "scripts"))

import nikasha  # noqa: E402

TOML = '''
[[check]]
name = "unit"
run = "%s"
quick = true
[[measure]]
name = "start"
run = "cat speed"
runs = 1
max = 100
worse = 20
noise = 1
'''


class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = os.path.join(self.tmp.name, "app")
        os.makedirs(self.repo)
        os.environ["NIKASHA_STATE"] = os.path.join(self.tmp.name, "state.json")
        self.addCleanup(os.environ.pop, "NIKASHA_STATE", None)
        self.git("init", "-q")
        self.commit(speed="50")

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.hooksPath=/dev/null", *args],
                              cwd=self.repo, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, speed, check="true"):
        for name, text in (("nikasha.toml", TOML % check), ("speed", speed)):
            with open(os.path.join(self.repo, name), "w") as f:
                f.write(text)
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "x")

    def do(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = nikasha.main(["--target", self.repo, *args])
        return code, out.getvalue()

    def release(self):
        self.assertEqual(self.do("run")[0], 0)
        self.assertEqual(self.do("gate", "--no-panel", "test")[0], 0)

    def test_a_pass_is_for_one_commit(self):
        self.assertEqual(self.do("gate", "--no-panel", "x")[0], 1)   # never ran
        self.release()
        self.git("tag", "-a", "v1", "-m", "v1")
        self.assertEqual(self.do("passed", "v1")[0], 0)              # an annotated tag, too
        self.commit(speed="50")
        self.assertEqual(self.do("passed", "HEAD")[0], 1)
        self.assertEqual(self.do("gate", "--no-panel", "x")[0], 1)

    def test_the_panel_is_needed_unless_said_why(self):
        self.do("run")
        code, out = self.do("gate")
        self.assertEqual(code, 1)
        self.assertIn("panel", out)
        self.assertEqual(self.do("gate", "--no-panel", " ")[0], 1)

    def test_uncommitted_changes_never_pass(self):
        with open(os.path.join(self.repo, "speed"), "w") as f:
            f.write("10")
        self.assertEqual(self.do("run")[0], 0)
        self.assertEqual(self.do("gate", "--no-panel", "x")[0], 1)
        self.git("checkout", "speed")
        self.assertEqual(self.do("gate", "--no-panel", "x")[0], 1)   # the run was on the dirty tree

    def test_slower_than_the_last_release_fails(self):
        self.release()
        self.commit(speed="59")
        self.assertEqual(self.do("run")[0], 0)
        self.commit(speed="61")
        code, out = self.do("run")
        self.assertEqual(code, 1)
        self.assertIn("worse than the last release (50)", out)
        self.commit(speed="101")
        self.assertIn("over its limit", self.do("run")[1])

    def test_a_broken_measure_fails(self):
        self.commit(speed="no number here")
        self.assertIn("must hold one number", self.do("run")[1])
        self.assertEqual(self.do("gate", "--no-panel", "x")[0], 1)

    def test_a_failing_check_and_quick(self):
        self.commit(speed="999", check="echo boom; false")
        code, out = self.do("run", "--quick")
        self.assertEqual(code, 1)
        self.assertIn("boom", out)
        self.assertNotIn("start", out)                               # quick skips the measures
        self.assertEqual(self.do("gate", "--no-panel", "x")[0], 1)   # and never counts for the gate

    def test_a_hanging_check_is_stopped_with_its_children(self):
        t = time.monotonic()
        code, _ = nikasha.sh("sleep 60 & sleep 60", self.repo, 0.3)
        self.assertIsNone(code)
        self.assertLess(time.monotonic() - t, 5)
        # a server left in the background doesn't hold up a check that ended
        self.assertEqual(nikasha.sh("sleep 60 & echo done", self.repo, 5), (0, "done\n"))

    def test_checks_that_change_the_repo_fail(self):
        self.commit(speed="50", check="echo x > left-behind")
        self.assertIn("changed while the checks ran", self.do("run")[1])

    def test_a_repository_git_cannot_read_is_not_clean(self):
        with open(os.path.join(self.repo, ".git", "index"), "wb") as f:
            f.write(b"broken")
        for args in (["run"], ["gate", "--no-panel", "test"]):
            with self.assertRaises(SystemExit) as e:
                nikasha.main(["--target", self.repo, *args])
            self.assertIn("git status failed", str(e.exception))

    def test_a_long_run_keeps_what_another_worktree_wrote_meanwhile(self):
        path = os.environ["NIKASHA_STATE"]
        other = "import json,os; p=os.environ['NIKASHA_STATE']; json.dump({'runs': {}, 'passed': {'f00': {'at': 'x'}}}, open(p, 'w'))"
        with open(os.path.join(self.repo, "extra"), "w") as f:
            f.write(other)
        with open(os.path.join(self.repo, "nikasha.toml"), "w") as f:
            f.write(TOML % "python3 extra")
        self.git("add", "-A")
        self.git("commit", "-qm", "check that writes")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(nikasha.main(["--target", self.repo, "run"]), 0)
        with open(path) as f:
            state = json.load(f)
        self.assertIn("f00", state["passed"])
        self.assertEqual(len(state["runs"]), 1)

    def test_a_reading_is_the_one_number_on_the_last_line(self):
        for out, value in (("90 of 100\n1,250 ms\n", 1250), ("5e-05", 5e-05), (".5 s", 0.5), ("-3.5", -3.5),
                           ("took 900 ms, run 2026-12-27", None),
                           ("", None), ("fine", None)):
            self.assertEqual(nikasha.reading(out), value, out)

    def test_what_it_would_not_check_is_refused(self):
        for text, said in ((TOML.replace("[[measure]]", "[[measures]]"), "measures"), ("[check]\nname = 'a'\nrun = 'b'\n", "check"),
                           (TOML.replace("runs = 1", "runs = '3'"), "numbers"),
                           (TOML.replace("runs = 1", "runs = 2.5"), "whole"),
                           (TOML.replace("max = 100", "max = nan"), "needs a max"), (TOML.replace("worse", "wrose"), "wrose"),
                           (TOML.replace("quick = true", ""), "nothing was checked")):
            with open(os.path.join(self.repo, "nikasha.toml"), "w") as f:
                f.write(text % "true" if "%s" in text else text)
            with self.assertRaises(SystemExit) as e:
                nikasha.main(["--target", self.repo, "run", "--quick"])
            self.assertIn(said, str(e.exception))

    def test_a_tiny_reading_is_read_whole(self):
        self.commit(speed="5e2")
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(nikasha.main(["--target", self.repo, "run"]), 1)
        self.assertIn("over its limit", out.getvalue())

    def test_a_damaged_state_says_which_file(self):
        with open(os.environ["NIKASHA_STATE"], "w") as f:
            f.write("{")
        with self.assertRaises(SystemExit) as e:
            nikasha.main(["--target", self.repo, "status"])
        self.assertIn(os.environ["NIKASHA_STATE"], str(e.exception))

    def test_stopping_it_stops_the_check(self):
        mark = os.path.join(self.tmp.name, "mark")
        with open(os.path.join(self.repo, "nikasha.toml"), "w") as f:
            f.write(TOML % f"echo $$ > {mark}; sleep 60")
        p = subprocess.Popen([sys.executable, nikasha.__file__, "--target", self.repo, "run"], stdout=subprocess.DEVNULL)
        end = time.time() + 10
        while not (os.path.exists(mark) and os.path.getsize(mark)) and time.time() < end:
            time.sleep(0.05)
        with open(mark) as f:
            pid = f.read().strip()
        p.terminate()
        p.wait(10)
        self.assertFalse(os.path.exists(f"/proc/{pid}"))

if __name__ == "__main__":
    unittest.main()
