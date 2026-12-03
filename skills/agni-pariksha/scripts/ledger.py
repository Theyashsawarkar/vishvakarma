#!/usr/bin/env python3
"""agni-pariksha's ledger: rounds, findings, verdicts and the gate, kept outside the repo.

  ledger.py [--target DIR] init --kind gui,cli --lenses ui,code,robustness [--max-rounds 8]
  ledger.py record --agent ui --round 1 --file ui.json   (the agent's JSON reply; '-' = stdin)
  ledger.py open [--agent ui]                             open findings, most severe first
  ledger.py resolve ID [ID...] --status fixed|rejected|wontfix|duplicate --note "..."
  ledger.py decide "text"                                 a settled decision every agent is told
  ledger.py brief AGENT                                   what to tell an agent: decisions, its closed findings
  ledger.py status | summary | gate                       gate exits 0 only when everyone is green on HEAD

The ledger is ~/.local/state/agni-pariksha/<target name>-<hash>/ledger.json,
or $AGNI_LEDGER. Every command but init finds it from --target (default: the
current directory's git top level).
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

SEVERITIES = ("blocker", "major", "minor", "nit")
CLOSED = ("fixed", "rejected", "wontfix", "duplicate")
TESTER = "tester"


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def git(target, *args):
    r = subprocess.run(["git", "-C", target, *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def toplevel(path):
    path = os.path.abspath(os.path.expanduser(path))
    return git(path, "rev-parse", "--show-toplevel") or path


def ledger_path(target):
    if os.environ.get("AGNI_LEDGER"):
        return os.environ["AGNI_LEDGER"]
    state = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    tag = hashlib.sha1(target.encode()).hexdigest()[:8]
    return os.path.join(state, "agni-pariksha", f"{os.path.basename(target)}-{tag}", "ledger.json")


def load(target):
    path = ledger_path(target)
    if not os.path.exists(path):
        sys.exit(f"no ledger for {target}: run init first")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(led):
    path = ledger_path(led["target"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".ledger")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(led, f, indent=1, ensure_ascii=False)
    os.replace(tmp, path)


def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


def finding_id(agent, f):
    key = f"{agent}|{norm(f.get('where', ''))}|{norm(f.get('title', ''))}"
    return f"{agent[:3]}-{hashlib.sha1(key.encode()).hexdigest()[:6]}"


def parse_reply(text):
    """The last JSON object in an agent's reply (it may come in a ```json fence)."""
    text = text.strip()
    try:
        return json.loads(text)
    except ValueError:
        pass
    dec = json.JSONDecoder()
    found = None
    for m in re.finditer(r"\{", text):
        try:
            obj, _ = dec.raw_decode(text[m.start():])
        except ValueError:
            continue
        if isinstance(obj, dict) and "verdict" in obj:
            found = obj
    if found is None:
        raise ValueError("no JSON object with a verdict in the reply")
    return found


def record(led, agent, rnd, reply, head, dirty):
    """Add an agent's verdict and findings; returns (verdict, new ids, reopened ids)."""
    findings = reply.get("findings") or []
    new, reopened, serious = [], [], 0
    for f in findings:
        sev = str(f.get("severity", "")).lower()
        if sev not in SEVERITIES:
            sev = "major"
        if sev != "nit":
            serious += 1
        fid = finding_id(agent, f)
        old = led["findings"].get(fid)
        if old:
            old["seen"].append(rnd)
            old["severity"] = sev
            if old["status"] == "fixed":
                old["status"] = "open"
                old["reopened"] = old.get("reopened", 0) + 1
                reopened.append(fid)
            continue
        led["findings"][fid] = {
            "id": fid, "agent": agent, "severity": sev, "status": "open",
            "title": str(f.get("title", "")), "where": str(f.get("where", "")),
            "why": str(f.get("why", "")), "fix": str(f.get("fix", "")),
            "test": str(f.get("test", "")), "round": rnd, "seen": [rnd], "note": "",
        }
        new.append(fid)
    said = str(reply.get("verdict", "")).lower()
    verdict = "green" if said == "green" and serious == 0 else "red"
    led["verdicts"].append({
        "agent": agent, "round": rnd, "verdict": verdict, "said": said,
        "commit": head, "dirty": dirty, "findings": len(findings), "at": now(),
    })
    if agent != TESTER and agent not in led["lenses"]:
        led["lenses"].append(agent)
    led["round"] = max(led.get("round", 0), rnd)
    return verdict, new, reopened


def latest(led):
    out = {}
    for v in led["verdicts"]:
        out[v["agent"]] = v
    return out


def gate(led, head, dirty):
    """(passed, reasons)."""
    reasons = []
    last = latest(led)
    for agent in [*led["lenses"], TESTER]:
        v = last.get(agent)
        if not v:
            reasons.append(f"{agent}: no verdict yet")
        elif v["verdict"] != "green":
            reasons.append(f"{agent}: red in round {v['round']}")
        elif v["commit"] != head or v["dirty"]:
            reasons.append(f"{agent}: green on {v['commit'][:8] or '?'}{' (dirty)' if v['dirty'] else ''}, not HEAD")
    if dirty:
        reasons.append("the working tree has uncommitted changes")
    if not head:
        reasons.append("the target is not a git repository with a commit")
    still = [f for f in led["findings"].values() if f["status"] == "open" and f["severity"] != "nit"]
    if still:
        reasons.append(f"{len(still)} open findings above nit")
    return not reasons, reasons


def order(fs):
    return sorted(fs, key=lambda f: (SEVERITIES.index(f["severity"]), f["agent"], f["id"]))


def show(f):
    line = f"{f['id']}  [{f['severity']}] {f['agent']}: {f['title']}"
    if f["where"]:
        line += f"\n      at {f['where']}"
    if f["fix"]:
        line += f"\n      fix: {f['fix']}"
    if f.get("reopened"):
        line += f"\n      came back after a fix ({f['reopened']}x)"
    return line


def head_state(target):
    return git(target, "rev-parse", "HEAD"), bool(git(target, "status", "--porcelain"))


def main(argv=None):
    p = argparse.ArgumentParser(prog="ledger.py", description=__doc__.splitlines()[0])
    p.add_argument("--target", default=".")
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--kind", default="")
    i.add_argument("--lenses", default="ui,code,robustness")
    i.add_argument("--max-rounds", type=int, default=8)
    i.add_argument("--force", action="store_true", help="start over, dropping the old ledger")
    r = sub.add_parser("record")
    r.add_argument("--agent", required=True)
    r.add_argument("--round", type=int, required=True)
    r.add_argument("--file", required=True)
    o = sub.add_parser("open")
    o.add_argument("--agent")
    s = sub.add_parser("resolve")
    s.add_argument("ids", nargs="+")
    s.add_argument("--status", choices=CLOSED + ("open",), required=True)
    s.add_argument("--note", default="")
    d = sub.add_parser("decide")
    d.add_argument("text")
    b = sub.add_parser("brief")
    b.add_argument("agent")
    for name in ("status", "summary", "gate"):
        sub.add_parser(name)
    a = p.parse_args(argv)

    a.target = toplevel(a.target)

    if a.cmd == "init":
        path = ledger_path(a.target)
        if os.path.exists(path) and not a.force:
            print(f"ledger exists: {path} (use --force to start over)")
            return 0
        lenses = [x.strip() for x in a.lenses.split(",") if x.strip() and x.strip() != TESTER]
        save({"target": a.target, "kind": a.kind, "lenses": lenses, "max_rounds": a.max_rounds,
              "round": 0, "started": now(), "findings": {}, "verdicts": [], "decisions": []})
        print(f"ledger: {path}\nlenses: {', '.join(lenses)} + tester")
        return 0

    led = load(a.target)
    head, dirty = head_state(a.target)

    if a.cmd == "record":
        if a.file == "-":
            text = sys.stdin.read()
        else:
            with open(a.file, encoding="utf-8") as f:
                text = f.read()
        try:
            reply = parse_reply(text)
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        commit = str(reply.get("commit") or head)
        if head and commit and not head.startswith(commit[:7]) and not commit.startswith(head[:7]):
            print(f"note: {a.agent} reviewed {commit[:8]}, HEAD is {head[:8]}", file=sys.stderr)
            commit_used, dirty_used = commit, False
        else:
            commit_used, dirty_used = head, dirty
        verdict, new, reopened = record(led, a.agent, a.round, reply, commit_used, dirty_used)
        save(led)
        said = reply.get("verdict")
        print(f"{a.agent} round {a.round}: {verdict.upper()}"
              + (f" (said {said}, but listed findings above nit)" if said == "green" and verdict == "red" else "")
              + f"; {len(new)} new, {len(reopened)} came back")
        if a.round > led["max_rounds"]:
            print(f"warning: past --max-rounds ({led['max_rounds']}): stop and ask the user")
        return 0

    if a.cmd == "open":
        fs = [f for f in led["findings"].values() if f["status"] == "open" and (not a.agent or f["agent"] == a.agent)]
        for f in order(fs):
            print(show(f))
        print(f"{len(fs)} open")
        return 0

    if a.cmd == "resolve":
        bad = [x for x in a.ids if x not in led["findings"]]
        if bad:
            print(f"error: no such finding: {', '.join(bad)}", file=sys.stderr)
            return 2
        if a.status in ("rejected", "wontfix") and not a.note:
            print("error: say why (--note)", file=sys.stderr)
            return 2
        for x in a.ids:
            led["findings"][x].update(status=a.status, note=a.note, closed=now())
        save(led)
        print(f"{len(a.ids)} {a.status}")
        return 0

    if a.cmd == "decide":
        led["decisions"].append({"text": a.text, "at": now()})
        save(led)
        print(f"{len(led['decisions'])} decisions")
        return 0

    if a.cmd == "brief":
        lines = [f"- {d['text']}" for d in led["decisions"]]
        for f in order(led["findings"].values()):
            if f["agent"] == a.agent and f["status"] in ("rejected", "wontfix", "duplicate"):
                lines.append(f"- not a finding: \"{f['title']}\" ({f['where']}): {f['status']}, {f['note']}")
        fixed = [f for f in led["findings"].values() if f["agent"] == a.agent and f["status"] == "fixed"]
        if fixed:
            lines.append("Fixed since you raised them (check they really are):")
            lines += [f"- {f['title']} ({f['where']}){': ' + f['note'] if f['note'] else ''}" for f in order(fixed)]
        print("\n".join(lines) or "(nothing settled yet)")
        return 0

    if a.cmd in ("status", "summary", "gate"):
        last = latest(led)
        print(f"{led['target']}  round {led['round']}/{led['max_rounds']}  HEAD {head[:8] or '?'}{' dirty' if dirty else ''}")
        for agent in [*led["lenses"], TESTER]:
            v = last.get(agent)
            mine = [f for f in led["findings"].values() if f["agent"] == agent]
            counts = {s: sum(1 for f in mine if f["severity"] == s and f["status"] == "open") for s in SEVERITIES}
            fixed = sum(1 for f in mine if f["status"] == "fixed")
            state = f"{v['verdict'].upper():5} r{v['round']} {v['commit'][:8]}" if v else "-    (not yet)"
            print(f"  {agent:12} {state}  open {counts['blocker']}b {counts['major']}M {counts['minor']}m {counts['nit']}n  fixed {fixed}")
        if a.cmd == "summary":
            by = {}
            for f in led["findings"].values():
                by.setdefault(f["status"], 0)
                by[f["status"]] += 1
            print("  findings: " + ", ".join(f"{n} {s}" for s, n in sorted(by.items())) if by else "  no findings")
            for d in led["decisions"]:
                print(f"  decided: {d['text']}")
        ok, reasons = gate(led, head, dirty)
        print("GATE: PASSED" if ok else "GATE: not yet\n" + "\n".join(f"  - {x}" for x in reasons))
        return 0 if ok or a.cmd != "gate" else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
