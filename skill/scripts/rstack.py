"""RStack 2.1. Local workflow controller for Codex. Python 3.11+, Git."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
import uuid
import threading
sys.dont_write_bytecode = True
import quality
import efficiency

ROOT = Path.cwd().resolve()
STATE = ROOT / ".rstack"
ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,47}")
SENSITIVE = re.compile(r"(?i)(?:-----BEGIN .*PRIVATE KEY|\b(?:sk-|ghp_|github_pat_|AKIA)[\w-]{12,}|(?:password|api[_-]?key|secret|token|authorization)\s*[:=]\s*\S+|://[^ /]+:[^ /]+@|\bbearer\s+\S{6,})")
FINAL = {"PASS", "PARTIAL", "FAIL", "BLOCKED"}
DONE = {"IMPLEMENTED", "VERIFIED", "COMPLETED"}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def packed(x):
    return json.dumps(x, ensure_ascii=True, separators=(",", ":"), sort_keys=True)


def digest(x):
    return hashlib.sha256(x).hexdigest()


def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def note(x):
    require(isinstance(x, str) and 0 < len(x.strip()) <= 6000 and not SENSITIVE.search(x),
            "Provide concise non-empty text without credentials.")
    return x


def read(path):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            require(k not in result, "Duplicate JSON field.")
            result[k] = v
        return result
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    require(isinstance(data, dict) and not SENSITIVE.search(packed(data)), "Expected a sanitized JSON object.")
    return data


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.PIPE)


def project():
    require(Path(os.fsdecode(git("rev-parse", "--show-toplevel")).strip()).resolve() == ROOT,
            "Run in the Git project root.")
    require(not git("ls-files", "--", ".rstack"), "Reserved .rstack path is tracked. Move state out of version control.")
    require(not STATE.is_symlink() and STATE.resolve() == STATE, "Unsafe state directory.")
    if STATE.exists():
        require((STATE / ".gitignore").is_file() and (STATE / ".gitignore").read_bytes() == b"*\n",
                "Existing .rstack is not RStack private storage.")
        require(all(not x.is_symlink() for x in STATE.iterdir()), "Refusing linked state files.")


def snapshot():
    # Cover tracked files (including staged additions) and non-ignored untracked files.
    paths = git("ls-files", "--cached", "--others", "--exclude-standard", "-z").split(b"\0")
    out = {}
    for raw in sorted(set(paths) - {b""}):
        key = os.fsdecode(raw)
        if key.startswith(".rstack/"):
            continue
        path = ROOT / key
        require(path.parent.resolve().is_relative_to(ROOT), "External directory link in project.")
        if path.is_symlink():
            out[key] = "link:" + digest(os.fsencode(os.readlink(path)))
        elif path.is_file():
            with path.open("rb") as stream:
                out[key] = str(path.stat().st_mode & 0o111) + ":" + hashlib.file_digest(stream, "sha256").hexdigest()
        elif path.exists():
            raise ValueError(f"Nested Git tree or special file requires separate verification: {key}")
    return out


def changed(a, b):
    return sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))


def overlaps(a, b):
    a, b = a.casefold(), b.casefold()
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def scope(path):
    note(path)
    parts = path.split("/")
    require(not re.search(r'[\\:*?"<>|\x00-\x1f]', path)
            and all(x and x == x.strip() and not x.endswith(".")
                    and x.casefold() not in (".git", ".rstack") for x in parts),
            f"Use literal project-relative paths without globs: {path}")
    require((ROOT / path).resolve().is_relative_to(ROOT), "Path escapes project.")
    require(all(not (ROOT.joinpath(*parts[:i])).is_symlink() for i in range(1, len(parts)+1)),
            "Use real paths for write scopes.")


def keys(obj, fields):
    require(isinstance(obj, dict) and set(obj) == set(fields.split()),
            f"Expected exactly these fields: {fields}")


def group(obj):
    require(isinstance(obj, dict) and obj and all(ID.fullmatch(k) for k in obj), "Need a nonempty object keyed by simple IDs.")


def refs(items, choices, empty=False):
    require(isinstance(items, list) and (empty or items) and all(isinstance(i, str) and i in choices for i in items)
            and len(set(items)) == len(items), "Missing, duplicate or unknown reference.")


def validate(p):
    keys(p, "goal constraints risks criteria tasks checks quality")
    for field in ("goal", "constraints", "risks"):
        note(p[field])
    for field in ("criteria", "tasks", "checks"):
        group(p[field])
    for v in p["criteria"].values():
        note(v)
    for t in p["tasks"].values():
        keys(t, "role output deps paths covers")
        note(t["role"])
        note(t["output"])
        refs(t["deps"], p["tasks"], True)
        refs(t["covers"], p["criteria"])
        require(isinstance(t["paths"], list), "Expected paths array.")
        for path in t["paths"]:
            scope(path)
    seen = set()
    while len(seen) < len(p["tasks"]):
        ready = {k for k,t in p["tasks"].items() if set(t["deps"]) <= seen} - seen
        require(ready, "Dependency cycle.")
        seen |= ready
    require("all" not in p["checks"], "Reserved check name: all")
    for c in p["checks"].values():
        keys({k:v for k,v in c.items() if k not in ("phase", "reuse")}, "argv covers proof min_pass")
        efficiency.validate(c, scope, require)
        refs(c["covers"], p["criteria"])
        args = c["argv"]
        require(isinstance(args, list) and args and all(note(x) for x in args), "Empty command.")
        require(Path(args[0]).name.lower() not in ("sh","bash","cmd","powershell","pwsh","zsh","cmd.exe","powershell.exe","pwsh.exe")
                and not args[0].lower().endswith((".bat",".cmd")), "Use direct executables.")
    for field in ("tasks","checks"):
        require(set().union(*(v["covers"] for v in p[field].values())) == set(p["criteria"]),
                f"Each criterion needs coverage by {field}.")
    quality.validate_plan(p)
    return digest(packed(p).encode())


def initialize(plan, workers, attempts):
    require(1 <= workers <= 4 and 0 <= attempts <= 3, "Use 1–4 workers and 0–3 retries.")
    h = validate(plan)
    files = snapshot()
    return dict(version=2, order=list(plan["tasks"]), refinement=None, red={}, round=uuid.uuid4().hex, plan=plan, hash=h, start=files, known=files, workers=workers, retries=attempts,
                tasks={i:dict(state="PENDING", repairs=0) for i in plan["tasks"]},
                checks={}, assessments={}, issues=[], lessons=[], history=[], actors=[], started=stamp())


def running(s):
    return [k for k,v in s["tasks"].items() if v["state"] == "RUNNING"]


def dispatch(s):
    tasks = s["tasks"]
    specs = s["plan"]["tasks"]
    active = running(s)
    require(not active, "Finish or interrupt the active wave first.")
    require(not s["issues"], "Resolve scope or drift issues before dispatch.")
    require(s["known"] == snapshot(), "Files changed. Run status, then reconcile.")
    batch, paths = {}, []
    for k in s["order"]:
        v = tasks[k]
        t = specs[k]
        if v["state"] not in ("PENDING","READY","RETRYING") or not all(tasks[d]["state"] in DONE for d in t["deps"]):
            continue
        v["state"] = "READY"
        for path in t["paths"]:
            scope(path)
        if any(overlaps(a,b) for a in paths for b in t["paths"]) or len(batch) >= s["workers"]:
            continue
        paths.extend(t["paths"])
        v.update(state="RUNNING", since=stamp())
        batch[k] = dict(t, criteria={i:s["plan"]["criteria"][i] for i in t["covers"]},
                        tests=[i for i,x in s["plan"]["checks"].items() if set(x["covers"]) & set(t["covers"])])
    require(batch, "No dispatchable tasks. Inspect status.")
    s["wave"] = list(batch)
    return batch


def invalidate(s):
    s["refinement"] = None
    s["round"] = uuid.uuid4().hex
    s["checks"].clear()
    s["assessments"].clear()
    s["lessons"].clear()
    for v in s["tasks"].values():
        if v["state"] in DONE:
            v["state"] = "IMPLEMENTED"


def finish(s, task, actor, result, state):
    require(task in running(s), "Task is not running.")
    v = s["tasks"][task]
    v.update(state=state, actor=note(actor), result=note(result))
    s["actors"].append(actor)
    invalidate(s)
    if not running(s):
        paths = [x for k in s.pop("wave") for x in s["plan"]["tasks"][k]["paths"]]
        now = snapshot()
        delta = changed(s["known"], now)
        s["issues"] = [x for x in delta if not any(x == p or x.startswith(p+"/") for p in paths)]
        s["known"] = now
        return dict(changed=delta, outside_scope=s["issues"])
    return dict(waiting=running(s))


def reopen(s, task, diagnosis):
    require(not running(s) and task in s["tasks"], "Finish the wave and select a task.")
    v = s["tasks"][task]
    require(v["state"] not in ("PENDING","READY","RETRYING"), "Task has not been attempted.")
    require(v["repairs"] < s["retries"], "Retry budget exhausted. Report blocker or explicitly replan.")
    v["repairs"] += 1
    dirty = {task}
    while True:
        new = {k for k,t in s["plan"]["tasks"].items() if set(t["deps"]) & dirty} - dirty
        if not new:
            break
        dirty |= new
    invalidate(s)
    for k in dirty:
        s["tasks"][k]["state"] = "RETRYING" if k == task else "PENDING"
    v["diagnosis"] = note(diagnosis)
    return sorted(dirty)


def execute(c, timeout, prior, verbose=False):
    argv = c["argv"]
    start = time.monotonic()
    require(1 <= timeout <= 3600, "Timeout must be between 1 and 3600 seconds.")
    # Keep raw output in the terminal. Do not store potentially sensitive logs.
    if os.name == "nt":
        exe = shutil.which(argv[0])
        if not exe:
            return dict(code=None, reason="Missing executable", at=stamp())
        require(exe.lower().endswith(".exe"), "Use an .exe on Windows, e.g. py or node.")
        argv = [exe, *argv[1:]]
    try:
        proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                start_new_session=os.name != "nt")
    except OSError as e:
        return dict(code=None, reason=type(e).__name__, at=stamp())
    # Keep a bounded tail in memory. Store only the digest and counts in SQLite.
    tail = bytearray()
    stream_hash = hashlib.sha256()
    def drain():
        while chunk := proc.stdout.read1(65536):
            stream_hash.update(chunk)
            tail.extend(chunk)
            del tail[:-262144]
            if not verbose:
                continue
            try:
                sys.stderr.buffer.write(chunk)
                sys.stderr.buffer.flush()
            except (OSError, AttributeError):
                pass
    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    try:
        code = proc.wait(timeout=timeout)
        reason = "exit"
    except (subprocess.TimeoutExpired, KeyboardInterrupt):
        if os.name == "nt":
            subprocess.run(["taskkill", "/pid", str(proc.pid), "/T", "/F"], capture_output=True)
        else:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        proc.kill()
        proc.wait()
        code, reason = None, "timeout or interrupt"
    reader.join(timeout=2)
    if reader.is_alive():
        return dict(code=None, reason="Output stream still open", at=stamp())
    proc.stdout.close()
    record = dict(code=code, reason=reason, seconds=round(time.monotonic()-start, 3),
                  at=stamp(), output_sha256=stream_hash.hexdigest())
    quality.evaluate_check(c, record, tail.decode("utf-8",errors="replace"), prior)
    return record


def check(s, name, timeout, mode, protect, affected=False, verbose=False):
    baseline = mode=="baseline"
    red = mode=="reproduce"
    require(name == "all" or name in s["plan"]["checks"], "Unknown check.")
    require(not running(s) and not s["issues"], "Close the wave and resolve issues first.")
    if red:
        require(protect, "Specify the unchanged regression test with --protect PATH.")
        for path in protect:
            scope(path)
            require(path in s["known"], "Regression file must be visible in the current Git working tree.")
        require(name != "all" and s["plan"]["checks"][name]["proof"]!="exit",
                "Choose a single behavioral test for reproduction.")
        require(not s["checks"] and not s["assessments"], "Reproduce before final checks.")
    elif baseline:
        require(all(t["state"] == "PENDING" for t in s["tasks"].values()) and s["known"] == s["start"],
                "Baseline only before work.")
    else:
        require(all(t["state"] in DONE for t in s["tasks"].values()), "Finish implementation first.")
    require(snapshot() == s["known"], "Files changed. Inspect and reconcile.")
    if mode == "verify":
        selected = [k for k in s["plan"]["checks"] if name in ("all", k)]
        if affected and green(s) and all(efficiency.decision(s,k)[1] == "inputs match" for k in selected):
            return {k:dict(s["checks"][k], reused=True, seconds=0,
                           selection="current evidence retained") for k in selected}
        invalidate_reviews(s)
        s["refinement"] = None
    results = s["red"] if red else s.setdefault("baseline", {}) if baseline else s["checks"]
    out = {}
    for k,c in s["plan"]["checks"].items():
        if name not in ("all", k):
            continue
        prior = {} if baseline or red else s.get("baseline",{}).get(k,{})
        key, why = efficiency.decision(s, k) if mode == "verify" else (None, mode)
        if affected and why == "inputs match":
            record = dict(s["cache"][k]["record"], reused=True, seconds=0,
                          selection=why, source_snapshot=s["cache"][k]["record"]["snapshot"])
        else:
            s.setdefault("cache", {}).pop(k, None)
            record = execute(c, timeout, prior, verbose)
            record.update(reused=False, selection=why if affected else "fresh " + mode)
            if key:
                record["signature"] = key
        if red:
            record["protected"] = {p:s["known"][p] for p in protect}
        elif not baseline and k in s["red"]:
            before = s["red"][k]
            drift = [p for p,h in before["protected"].items() if s["known"].get(p)!=h]
            floor = before.get("failed",0)+before.get("passed",0)
            if drift or record.get("passed",0)<floor:
                record.update(code=record["code"] or 1,reason="Regression test changed or the reproduced suite shrank.", changed_tests=drift)
        record["snapshot"] = digest(packed(s["known"]).encode())
        out[k] = results[k] = record
        delta = changed(s["known"], snapshot())
        if delta:
            s["issues"] = delta
            record.update(code=None, reason="check changed files", changed=delta)
            invalidate(s)
            s["cache"] = {}
            break
        if key and record["code"] == 0 and not record["reused"]:
            s["cache"][k] = {"key":key, "record":record.copy()}
    if red or baseline:
        return out
    state = "VERIFIED" if green(s) else "IMPLEMENTED"
    for task in s["tasks"].values():
        task["state"] = state
    return out


def invalidate_reviews(s):
    s["round"] = uuid.uuid4().hex
    s["assessments"].clear()
    s["lessons"].clear()
    for t in s["tasks"].values():
        if t["state"] == "COMPLETED":
            t["state"] = "VERIFIED"


def green(s):
    return (all(s["checks"].get(k, {}).get("code") == 0 for k in s["plan"]["checks"])
            and not efficiency.stale(s))


def refinement(s, data):
    require(not running(s) and not s["issues"] and green(s) and snapshot()==s["known"],
            "Require clean verified files before refinement.")
    if "bug" in s["plan"]["quality"]["profiles"]:
        require(any(record.get("failed",0)>0 and record.get("code") not in (0,None)
                    and record.get("snapshot")!=digest(packed(s["known"]).encode())
                    for record in s["red"].values()),
                "Capture a failing regression with reproduce before applying the fix.")
    require(not s["assessments"], "Rerun verification before revising the refinement.")
    s["refinement"] = quality.validate_refinement(s,data,STATE)
    s["round"] = uuid.uuid4().hex
    return dict(ticket=s["round"], next_action="Request independent review.")


def assessment(s, role, data):
    require(s.get("refinement") and not quality.stale_artifacts(s,STATE), "Require current refinement and artifacts.")
    require(role not in s["assessments"], "Assessment already recorded. Address findings and reverify.")
    keys(data, "ticket actor independent verdict evidence findings")
    require(data["ticket"] == s["round"], "Stale assessment ticket. Read status and reassess.")
    require(not s["issues"] and snapshot() == s["known"] and green(s) and all(
        t["state"] in DONE for t in s["tasks"].values()), "Require passing checks on current files first.")
    actor = note(data["actor"])
    require(type(data["independent"]) is bool and data["verdict"] in FINAL, "Invalid assessment.")
    if data["independent"]:
        require(quality.identity(actor) not in {quality.identity(a) for a in s["actors"] + ["parent","self","local"]},
                "Implementer cannot claim independence.")
        if role == "evaluate":
            require(quality.identity(actor) != quality.identity(s["assessments"].get("review",{}).get("actor","")), "Use a separate evaluator.")
    if role == "evaluate":
        require(s["assessments"].get("review",{}).get("verdict") == "PASS", "Pass review before evaluation.")
    require(isinstance(data["findings"],list), "Expected a list of unresolved findings.")
    for f in data["findings"]:
        keys(f, "severity detail")
        note(f["detail"])
        require(f["severity"] in ("critical","high","medium","low"), "Unknown severity.")
        require(data["verdict"] != "PASS" or f["severity"] not in ("critical","high"), "Blocking finding.")
    group(data["evidence"])
    require(set(data["evidence"]) == set(s["plan"]["criteria"]), "Cover every criterion exactly once.")
    for k,e in data["evidence"].items():
        keys(e, "check observation verdict")
        require(e["check"] in s["checks"] and k in s["plan"]["checks"][e["check"]]["covers"],
                "Evidence must reference a covering check.")
        require(s["plan"]["checks"][e["check"]]["proof"]!="exit", "Cite behavioral evidence.")
        quality.describe(note(e["observation"]))
        require(e["verdict"] in FINAL and (data["verdict"] != "PASS" or e["verdict"] == "PASS"),
                "Unmet criterion.")
    if role == "review":
        invalidate_reviews(s)
    else:
        s["round"] = uuid.uuid4().hex
    s["lessons"].clear()
    s["assessments"][role] = data
    done = verdict(s, [])
    for t in s["tasks"].values():
        t["state"] = "COMPLETED" if done=="COMPLETE" else "VERIFIED"
    return done


def verdict(s, drift):
    states = {v["state"] for v in s["tasks"].values()}
    reviews = list(s["assessments"].values())
    if s.get("version")!=2 or digest(packed(s["plan"]).encode())!=s["hash"] or quality.stale_artifacts(s,STATE) or drift or s["issues"] or states & {"BLOCKED","CANCELLED"} or any(
            c["code"] is None for c in s["checks"].values()) or any(r["verdict"]=="BLOCKED" for r in reviews):
        return "BLOCKED"
    if "FAILED" in states or any(c["code"]!=0 for c in s["checks"].values()) or any(
            r["verdict"]=="FAIL" for r in reviews):
        return "FAILED"
    if s.get("refinement") and states <= DONE and green(s) and len(reviews)==2 and all(
            r["verdict"]=="PASS" and r["independent"] for r in reviews):
        return "COMPLETE"
    return "PARTIAL"


def head():
    result = subprocess.run(["git","rev-parse","--verify","HEAD"], capture_output=True)
    return result.stdout.decode().strip() if result.returncode == 0 else None


def brief(s):
    full = report(s)
    output = {k:full[k] for k in ("status","next_action","hash","ticket","snapshot")}
    output["work"] = full["work"]
    output["tasks"] = {k:t["state"] for k,t in s["tasks"].items()}
    output["drift_count"] = len(full["drift"])
    output["drift_sample"] = full["drift"][:5]
    output["stale_checks"] = efficiency.stale(s)
    output["checkpoint"] = full["checkpoint"]
    output["checks"] = compact(s["checks"])
    output["workers"] = s["workers"]
    output["active_seconds"] = full["active_seconds"]
    output["issues"] = full["issues"][:5]
    output["pending_checks"] = [k for k in s["plan"]["checks"]
                                if s["checks"].get(k, {}).get("code") != 0 or k in output["stale_checks"]]
    output["next_verification"] = {k:efficiency.decision(s,k)[1] for k in s["plan"]["checks"]} if (
        not full["drift"] and not running(s) and not full["issues"]) else None
    return output


def compact(records):
    return {k:{f:v for f,v in item.items() if f in (
        "code","exit_code","changed_tests","reason","seconds","passed","failed","skipped","selection","reused")}
        for k,item in records.items()}


def report(s):
    files = snapshot()
    drift = changed(s["known"], files)
    status = verdict(s, drift)
    active = {k:int((dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(s["tasks"][k]["since"])).total_seconds()) for k in running(s)}
    if s.get("version")!=2:
        action = "Legacy run. Preserve the evidence and start a new v2 plan with --archive."
    elif digest(packed(s["plan"]).encode())!=s["hash"]:
        action = "Frozen plan integrity failed. Inspect state before rebuilding."
    elif quality.stale_artifacts(s,STATE):
        action = "UI evidence changed. Reverify and inspect both current views."
    elif active:
        action = "Inspect active work and finish each task. Interrupt only after confirming the worker stopped."
    elif drift or s["issues"]:
        action = "Inspect changes and reconcile with an explanation before continuing."
    elif any(t["state"] in ("FAILED","BLOCKED","CANCELLED") for t in s["tasks"].values()):
        action = "Investigate the affected task, then retry within budget or report the blocker."
    elif any(t["state"] not in DONE for t in s["tasks"].values()):
        action = "Dispatch next wave."
    elif not green(s):
        action = "Inspect checks, diagnose failures, run outstanding verification."
    elif any(r["verdict"]!="PASS" for r in s["assessments"].values()):
        action = "Address findings, retry affected tasks, and repeat verification."
    elif not s.get("refinement"):
        action = "Inspect integrated quality and submit refine. Reopen tasks for any required changes."
    elif "review" not in s["assessments"]:
        action = "Request independent review."
    elif "evaluate" not in s["assessments"]:
        action = "Request independent evaluation against original criteria."
    elif status!="COMPLETE":
        action = "Missing independence. Seek fresh review and evaluation or report PARTIAL."
    else:
        action = "Record any validated lesson and deliver."
    checkpoint = s.get("checkpoint")
    if checkpoint:
        current = (checkpoint["snapshot"] == digest(packed(files).encode())
                   and checkpoint["ticket"] == s["round"] and checkpoint["head"] == head())
        checkpoint = dict(checkpoint, current=current)
        if current and status == "COMPLETE":
            action = checkpoint["next"]
    return dict(checkpoint=checkpoint, work=efficiency.summary(s), version=s.get("version",1),refinement=s.get("refinement"),red=s.get("red",{}),ticket=s["round"], status=status, next_action=action, active_seconds=active, drift=drift, issues=s["issues"],
                changed=changed(s["start"], files), snapshot=digest(packed(files).encode()),
                **{k:s[k] for k in ("started","hash","plan","workers","retries","tasks","checks","assessments","lessons")}, baseline=s.get("baseline",{}))


def operate(s, a):
    op = a.op
    if op == "usage":
        require(a.seconds is not None or a.tokens is not None, "Supply host counts or elapsed seconds.")
        require(a.seconds is None or 0 <= a.seconds <= 31536000, "Invalid duration.")
        require(a.tokens is None or a.tokens >= 0, "Invalid token count.")
        return dict(phase=a.phase, seconds=a.seconds, tokens=a.tokens)
    if op == "checkpoint":
        require(len(a.done) <= 300 and len(a.next) <= 300, "Keep each handoff under 300 characters.")
        require(not running(s) and snapshot() == s["known"], "Inspect drift and close workers first.")
        s["checkpoint"] = dict(done=note(a.done), next=note(a.next), at=stamp(),
                               snapshot=digest(packed(s["known"]).encode()),
                               head=head(), ticket=s["round"])
        return s["checkpoint"]
    if op == "dispatch":
        return dispatch(s)
    if op == "finish":
        return finish(s, a.task, a.actor, a.result, a.state)
    if op == "retry":
        return reopen(s, a.task, a.reason)
    if op == "reconcile":
        require(not running(s), "Close active tasks first.")
        now = snapshot()
        delta = sorted(set(changed(s["known"],now)) | set(s["issues"]))
        require(delta, "No changes to reconcile.")
        invalidate(s)
        s.update(issues=[], known=now)
        return dict(inspected=delta, reason=note(a.reason))
    if op=="refine":
        return refinement(s,read(a.file))
    if op in ("baseline","verify","reproduce"):
        require(1 <= a.timeout <= 3600, "Timeout must be between 1 and 3600 seconds.")
        require(a.approve == s["hash"], "Inspect the frozen plan and supply its full hash with --approve.")
        return check(s, a.name, a.timeout, op, getattr(a,"protect",[]),
                     getattr(a, "affected", False), a.verbose)
    if op in ("review","evaluate"):
        return assessment(s, op, read(a.file))
    if op == "learn":
        require(report(s)["status"]=="COMPLETE", "Lessons require completed independent acceptance.")
        item = read(a.file)
        keys(item, "context cause rule scope check")
        for value in item.values():
            note(value)
        require(item["check"] in s["checks"], "Reference a verified check.")
        if not any(" ".join(t["rule"].casefold().split())==" ".join(item["rule"].casefold().split()) for t in s["lessons"]):
            s["lessons"].append(item)
        return s["lessons"]
    if op in ("resume","summary") or (op == "report" and a.brief):
        return brief(s)
    if op in ("status","report"):
        return report(s)
    if op == "history":
        return s["history"]
    raise ValueError("Unknown operation.")


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="op", required=True)
    p = sub.add_parser("checkpoint")
    p.add_argument("--done", required=True)
    p.add_argument("--next", required=True)
    p = sub.add_parser("usage")
    p.add_argument("phase", choices=efficiency.PHASES)
    p.add_argument("--seconds", type=float)
    p.add_argument("--tokens", type=int)
    for op in ("resume","summary","dispatch","status","report","history","doctor","lessons","prepare","discover"):
        p = sub.add_parser(op)
        if op == "report":
            p.add_argument("--brief", action="store_true")
    for op in ("start","inspect","learn","review","evaluate","refine"):
        p = sub.add_parser(op)
        p.add_argument("file")
        if op == "start":
            p.add_argument("--workers",type=int,default=1)
            p.add_argument("--retries",type=int,default=3)
            p.add_argument("--archive",action="store_true",help="Save the old run before starting another.")
    p = sub.add_parser("finish")
    p.add_argument("task")
    p.add_argument("actor")
    p.add_argument("result")
    p.add_argument("--state",choices=["IMPLEMENTED","FAILED","BLOCKED","CANCELLED"],default="IMPLEMENTED")
    for op in ("retry","reconcile"):
        p = sub.add_parser(op)
        if op == "retry":
            p.add_argument("task")
        p.add_argument("reason")
    for op in ("baseline","verify","reproduce"):
        p = sub.add_parser(op)
        p.add_argument("name",nargs="?",default="all")
        p.add_argument("--timeout",type=int,default=300)
        p.add_argument("--approve",required=True)
        p.add_argument("--verbose",action="store_true")
        if op == "verify":
            p.add_argument("--affected",action="store_true")
        if op=="reproduce":
            p.add_argument("--protect",action="append",required=True)
    return parser.parse_args()


def main():
    a = cli()
    project()
    if a.op=="discover":
        return quality.discover(snapshot()),0
    if a.op == "doctor":
        return dict(python=sys.version.split()[0], git=git("--version").decode().strip(),
                    codex=bool(shutil.which("codex")), files=len(snapshot()), initialized=(STATE/"runs.db").is_file()),0
    if a.op == "inspect":
        plan = read(a.file)
        return dict(hash=validate(plan), plan=plan),0
    if not STATE.exists() and a.op in ("prepare","start"):
        STATE.mkdir(mode=0o700)
        (STATE/".gitignore").write_bytes(b"*\n")
    if a.op == "prepare":
        return dict(directory=".rstack", ready=True),0
    dbfile = STATE/"runs.db"
    require(a.op=="start" or dbfile.is_file(), "No run. Use start first.")
    db = sqlite3.connect(dbfile,timeout=5)
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, data TEXT NOT NULL)")
        row = db.execute("SELECT id,data FROM runs ORDER BY id DESC LIMIT 1").fetchone()
        require(row or a.op=="start", "No run.")
        s = json.loads(row[1]) if row else None
        if a.op=="lessons":
            rules = {}
            for (raw,) in db.execute("SELECT data FROM runs ORDER BY id"):
                for item in json.loads(raw)["lessons"]:
                    rules[" ".join(item["rule"].casefold().split())] = item
            return list(rules.values()),0
        if a.op=="start":
            require(not row or (a.archive and (not running(s) or s.get("version")!=2)), "Active run. Use status or --archive after closing workers.")
            s = initialize(read(a.file),a.workers,a.retries)
            run = db.execute("INSERT INTO runs(data) VALUES(?)",("{}",)).lastrowid
            out = dict(run=run,hash=s["hash"],workers=s["workers"],tasks=s["order"])
        else:
            run = row[0]
            if a.op not in ("history","report","status","summary","resume"):
                require(s.get("version")==2, "Legacy run is read-only. Use a new v2 plan and start --archive.")
                require(digest(packed(s["plan"]).encode())==s["hash"],"Frozen plan integrity check failed.")
                if a.op in ("baseline","verify","reproduce"):
                    validate(s["plan"])
            out = operate(s,a)
        if a.op in ("status","history","report","summary","resume"):
            return out, int(a.op=="report" and out["status"]!="COMPLETE")
        event = dict(at=stamp(),operation=a.op)
        if a.op in ("checkpoint","usage"):
            event[a.op] = out
        if a.op == "verify" and green(s) and any(
                r.get("selection") != "current evidence retained" for r in out.values()):
            event["verified"] = digest(packed(s["known"]).encode())
        if a.op in ("baseline","verify","reproduce","reconcile","dispatch","finish","retry"):
            event["outcome"] = out
        if a.op=="refine":
            event["refinement"]=s["refinement"]
        if a.op in ("review","evaluate"):
            event["decision"] = s["assessments"][a.op]
        if a.op in ("finish","retry"):
            event["task"] = a.task
            event["details"] = s["tasks"][a.task].copy()
        s["history"].append(event)
        db.execute("UPDATE runs SET data=? WHERE id=?", (packed(s),run))
        db.commit()
        bad = a.op in ("verify","baseline") and any(x["code"]!=0 for x in out.values())
        if a.op == "verify" and a.name == "all" and not green(s):
            bad = True
        if a.op=="reproduce":
            bad = not all(v.get("failed",0)>0 and v.get("exit_code") not in (None,0) for v in out.values()) or bool(s["issues"])
        if a.op in ("baseline","verify","reproduce") and not a.verbose:
            out = compact(out)
        return out,int(bad)
    finally:
        db.close()


if __name__ == "__main__":
    try:
        output, code = main()
        print(json.dumps(output, indent=2,ensure_ascii=True))
        sys.exit(code)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error, subprocess.SubprocessError) as err:
        print("RStack:",str(err),file=sys.stderr)
        sys.exit(2)
