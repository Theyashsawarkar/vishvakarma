#!/usr/bin/env python3
"""nikasha's gate: a repo's checks and speed budgets, remembered per commit.

  nikasha.py [--target DIR] run [--quick]          run nikasha.toml's checks (and, without --quick, its measures)
  nikasha.py [--target DIR] gate [--no-panel WHY]  exit 0 only if the full run and agni-pariksha's panel are green on HEAD
  nikasha.py [--target DIR] passed COMMIT          exit 0 if that commit went through the gate (the pre-push hook asks)
  nikasha.py [--target DIR] status                 the last run and the baseline

State: ~/.local/state/nikasha/<repo>-<hash>.json, or $NIKASHA_STATE.
"""
import argparse
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
import re
import signal
import statistics
import subprocess
import sys
import tempfile
import time
import tomllib

LEDGER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "agni-pariksha", "scripts", "ledger.py")


def git(target, *args):
    r = subprocess.run(["git", "-C", target, *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def tree(target):
    """(HEAD, has it uncommitted changes); a repository git can't read is no clean one."""
    out = []
    for args in (["rev-parse", "HEAD"], ["status", "--porcelain"]):
        r = subprocess.run(["git", "-C", target, *args], capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"git {args[0]} failed in {target}: {r.stderr.strip()}")
        out.append(r.stdout.strip())
    return out[0], bool(out[1])


def state_path(target):
    if os.environ.get("NIKASHA_STATE"):
        return os.environ["NIKASHA_STATE"]
    # every worktree of a repo shares its history: the common git folder names it
    common = os.path.realpath(os.path.join(target, git(target, "rev-parse", "--git-common-dir")))
    base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    name = os.path.basename(os.path.dirname(common)) or "repo"
    return os.path.join(base, "nikasha", f"{name}-{hashlib.sha1(common.encode()).hexdigest()[:8]}.json")


def load(target):
    try:
        with open(state_path(target), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"runs": {}, "passed": {}}
    except ValueError as e:
        sys.exit(f"{state_path(target)} is damaged ({e}): move it aside, then run the gate again")


def keep(target, what, commit, entry):
    """Adds one entry to the state as it is now: another worktree may have written during a long run."""
    path = state_path(target)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = load(target)
        state[what][commit] = entry
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=1, ensure_ascii=False)
        os.replace(tmp, path)


def config(target):
    path = os.path.join(target, "nikasha.toml")
    try:
        with open(path, "rb") as f:
            c = tomllib.load(f)
    except FileNotFoundError:
        sys.exit(f"no nikasha.toml in {target}: write one first (see the skill, step 2)")
    except tomllib.TOMLDecodeError as e:
        sys.exit(f"{path}: {e}")
    wrong = [k for k in c if k not in ("check", "measure")] + [k for k in ("check", "measure") if not isinstance(c.get(k, []), list)]
    if wrong:
        sys.exit(f"{path}: only [[check]] and [[measure]] go here, not {', '.join(wrong)}")
    names = [x.get("name") for x in [*c.get("check", []), *c.get("measure", [])]]
    if not c.get("check"):
        sys.exit(f"{path}: no [[check]]")
    for x in [*c.get("check", []), *c.get("measure", [])]:
        if not x.get("name") or not x.get("run"):
            sys.exit(f"{path}: every check and measure needs a name and a run")
        if any(k in x and (isinstance(x[k], bool) or not isinstance(x[k], (int, float))) for k in ("timeout", "runs", "worse", "noise")):
            sys.exit(f"{path}: {x['name']!r}: timeout, runs, worse and noise are numbers")
        odd = set(x) - {"name", "run", "quick", "timeout", "unit", "runs", "max", "worse", "noise"}
        if odd:
            sys.exit(f"{path}: {x['name']!r} has {', '.join(sorted(odd))}: not a key it knows")
        if names.count(x["name"]) > 1:
            sys.exit(f"{path}: two are called {x['name']!r}")
    for m in c.get("measure", []):
        if not isinstance(m.get("max"), (int, float)) or not math.isfinite(m["max"]):
            sys.exit(f"{path}: measure {m['name']!r} needs a max")
        if not isinstance(m.get("runs", 3), int):
            sys.exit(f"{path}: {m['name']!r}: runs is a whole number")
    return c


def sh(cmd, cwd, timeout):
    """(exit code, output); the whole process group goes at the limit, and nothing it started stays."""
    with tempfile.TemporaryFile("w+", errors="replace") as out:   # a file: a child left behind can't hold a pipe open
        p = subprocess.Popen(["bash", "-c", cmd], cwd=cwd, stdin=subprocess.DEVNULL, stdout=out,
                             stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            code = None
        finally:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
        out.seek(0)
        return code, out.read()


def reading(out):
    """The number on the last line, or None when there isn't exactly one: "1,250 ms" is 1250, and a date beside it is a guess."""
    last = out.strip().splitlines()[-1:] or [""]
    nums = re.findall(r"-?(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?", last[0])
    return float(nums[0].replace(",", "")) if len(nums) == 1 else None


def baseline(target, state, head):
    """The readings of the last commit before HEAD that passed."""
    best = None
    for commit, p in state["passed"].items():
        if commit == head or not p.get("measures"):
            continue
        r = subprocess.run(["git", "-C", target, "merge-base", "--is-ancestor", commit, head], capture_output=True)
        if r.returncode == 0 and (best is None or p["at"] > best["at"]):
            best = {**p, "commit": commit}
    return best


def judge(m, value, base):
    """Why a reading fails its budget, or ''."""
    if value > m["max"]:
        return f"over its limit of {m['max']:g}"
    if base is not None and "worse" in m:
        loss = value - base
        if loss > m.get("noise", 0) and loss > base * m["worse"] / 100:
            return f"worse than the last release ({base:g})" + (f" by {loss / base:.0%}" if base else "")
    return ""


def run(target, quick):
    c, state = config(target), load(target)
    head, dirty = tree(target)
    if quick and not any(k.get("quick") for k in c["check"]):
        sys.exit("no check is marked quick: nothing was checked")
    failed, measures = [], {}
    for k in c["check"]:
        if quick and not k.get("quick"):
            continue
        t = time.monotonic()
        code, out = sh(k["run"], target, k.get("timeout", 600))
        took = time.monotonic() - t
        print(f"  {'ok    ' if code == 0 else 'FAILED'}  {k['name']}  ({took:.1f} s)", flush=True)
        if code != 0:
            failed.append(k["name"])
            print("    " + ("stopped at its time limit" if code is None else f"exit {code}"))
            print("".join(f"    | {line}\n" for line in out.rstrip().splitlines()[-25:]), end="")
    if not quick:
        base = baseline(target, state, head)
        for m in c.get("measure", []):
            values, why, out = [], "", ""
            for _ in range(max(1, m.get("runs", 3))):
                code, out = sh(m["run"], target, m.get("timeout", 600))
                value = reading(out)
                if code != 0 or value is None:
                    why = "stopped at its time limit" if code is None else f"exit {code}" if code else "its last line must hold one number"
                    break
                values.append(value)
            unit = m.get("unit", "")
            if not why:
                value = statistics.median(values)
                was = (base or {}).get("measures", {}).get(m["name"])
                why = judge(m, value, was)
                measures[m["name"]] = value
                print(f"  {'FAILED' if why else 'ok    '}  {m['name']}: {value:g} {unit}"
                      f"  (runs {min(values):g} to {max(values):g}, limit {m['max']:g}"
                      + (f", last release {was:g})" if was is not None else ")") + (f"  {why}" if why else ""), flush=True)
            else:
                print(f"  FAILED  {m['name']}: {why}")
                print("".join(f"    | {line}\n" for line in out.rstrip().splitlines()[-10:]), end="")
            if why:
                failed.append(m["name"])
        if tree(target) != (head, dirty):
            failed.append("clean tree")
            print("  FAILED  the repository changed while the checks ran")
            print("".join(f"    | {line}\n" for line in git(target, "status", "--short").splitlines()[:10]), end="")
        keep(target, "runs", head, {"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "dirty": dirty,
                                    "failed": failed, "measures": measures})
    print(f"{'QUICK' if quick else 'RUN'}: {'FAILED: ' + ', '.join(failed) if failed else 'all ok'}"
          f" on {head[:8]}{' (dirty)' if dirty else ''}")
    return 1 if failed else 0


def gate(target, no_panel):
    config(target)
    state, reasons = load(target), []
    head, dirty = tree(target)
    r = state["runs"].get(head)
    if dirty:
        reasons.append("the working tree has uncommitted changes")
    if not r:
        reasons.append("no full run on HEAD (nikasha.py run)")
    else:
        if r["dirty"]:
            reasons.append("the run was on uncommitted changes")
        if r["failed"]:
            reasons.append("failed: " + ", ".join(r["failed"]))
    if no_panel is None:
        p = subprocess.run([sys.executable, LEDGER, "--target", target, "gate"], capture_output=True, text=True)
        if p.returncode != 0:
            reasons.append("the panel isn't green on HEAD:\n    " + (p.stdout + p.stderr).strip().replace("\n", "\n    "))
    elif not no_panel.strip():
        reasons.append("--no-panel needs a reason")
    if reasons:
        print("NIKASHA: not yet\n" + "\n".join(f"  - {x}" for x in reasons))
        return 1
    keep(target, "passed", head, {"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                                  "measures": r["measures"], **({"no_panel": no_panel} if no_panel else {})})
    print(f"NIKASHA: PASSED on {head[:8]}" + (f" (no panel: {no_panel})" if no_panel else ""))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="nikasha.py", description=__doc__.splitlines()[0])
    p.add_argument("--target", default=".")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run").add_argument("--quick", action="store_true")
    sub.add_parser("gate").add_argument("--no-panel", metavar="WHY")
    sub.add_parser("passed").add_argument("commit")
    sub.add_parser("status")
    a = p.parse_args(argv)
    target = git(os.path.abspath(a.target), "rev-parse", "--show-toplevel")
    if not target:
        sys.exit(f"{a.target} is not in a git repository")
    if a.cmd == "run":
        return run(target, a.quick)
    if a.cmd == "gate":
        return gate(target, a.no_panel)
    state = load(target)
    if a.cmd == "passed":
        commit = git(target, "rev-parse", "--verify", "-q", a.commit + "^{commit}")   # a tag object, too
        return 0 if commit in state["passed"] else 1
    head = git(target, "rev-parse", "HEAD")
    base = baseline(target, state, head)
    print(f"HEAD {head[:8]}: {'passed' if head in state['passed'] else state['runs'].get(head, 'not run')}")
    print(f"baseline: {base['commit'][:8] + ' ' + json.dumps(base['measures']) if base else 'none yet'}")
    return 0


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))   # so a check under way is stopped too (sh's finally)
    sys.exit(main())
