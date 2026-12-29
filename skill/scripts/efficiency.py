"""Local verification selection and compact run accounting for RStack."""
from collections import Counter
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sys

PHASES = ("planning", "implementation", "tests", "browser", "review", "evaluation", "delivery")


def validate(c, scope, require):
    require(c.get("phase", "tests") in ("tests", "browser"), "Expected tests or browser phase.")
    if "reuse" not in c:
        return
    rule = c["reuse"]
    require(isinstance(rule, dict) and set(rule) == {"inputs", "env", "runtime"},
            "Reuse needs inputs, env and runtime.")
    require(isinstance(rule["inputs"], list) and rule["inputs"], "Declare test and source paths.")
    for path in rule["inputs"]:
        scope(path)
    require(isinstance(rule["env"], list) and all(isinstance(v, str) and
            re.fullmatch("[A-Za-z_][A-Za-z_0-9]*", v) for v in rule["env"]), "Invalid environment name.")
    require(isinstance(rule["runtime"], str) and re.fullmatch("[a-zA-Z0-9_.+-]{1,100}", rule["runtime"]),
            "Provide a non-secret runtime revision.")
    require(c["proof"] != "exit" and c.get("phase") != "browser",
            "Browser checks and auxiliary commands require fresh execution.")


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def matches(path, inputs):
    return any(path == root or path.startswith(root + "/") for root in inputs)


def signature(s, name):
    """Unknown files affect every check. Shared dependencies belong in every consumer."""
    checks = s["plan"]["checks"]
    check = checks[name]
    rule = check.get("reuse")
    if not rule or name in s.get("red", {}):
        return None
    files = s["known"]
    if any(not any(matches(path, [root]) for path in files) for root in rule["inputs"]):
        return None
    if any(v.startswith("link:") for v in files.values()):
        return None
    exe = shutil.which(check["argv"][0])
    if not exe or not Path(exe).is_file():
        return None
    mapped = [path for item in checks.values() for path in item.get("reuse", {}).get("inputs", [])]
    selected = {}
    for path, value in files.items():
        if matches(path, rule["inputs"]):
            selected[path] = value
        elif path == "README.md" or (path.startswith("docs/") and path.endswith(".md")):
            continue
        elif not matches(path, mapped):
            selected[path] = value
    env = {key: os.getenv(key) for key in [*rule["env"], "PATH", "PYTHONPATH", "VIRTUAL_ENV",
                                          "NODE_OPTIONS", "LANG", "TZ", "CI"]}
    with open(exe, "rb") as stream:
        binary = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"files": fingerprint(selected), "environment": fingerprint(env),
            "runtime": fingerprint([sys.version, platform.platform(), exe, binary, rule["runtime"]]),
            "contract": fingerprint([s["hash"], s.get("baseline", {}).get(name), "reuse-1"])}


def decision(s, name):
    key = signature(s, name)
    previous = s.get("cache", {}).get(name)
    if not key:
        return key, "fresh evidence required"
    if not previous:
        return key, "no reusable pass"
    for part in key:
        if previous["key"].get(part) != key[part]:
            return key, part + " changed"
    return key, "inputs match"


def stale(s):
    return [name for name, result in s["checks"].items()
            if result.get("signature") and signature(s, name) != result["signature"]]


def summary(s):
    phases = {p: {"runs": 0, "seconds": 0.0} for p in PHASES}
    misses = Counter()
    executions = Counter()
    reused = Counter()
    retries = []
    tokens = Counter()
    last = None
    for event in s["history"]:
        op = event["operation"]
        if op in ("verify", "baseline", "reproduce"):
            for name, record in event["outcome"].items():
                if record.get("reused"):
                    reused[name] += 1
                    continue
                phase = s["plan"]["checks"][name].get("phase", "tests")
                phases[phase]["runs"] += 1
                phases[phase]["seconds"] += record.get("seconds", 0)
                executions[name] += 1
                if record.get("code") != 0:
                    misses[name] += 1
        if op == "retry":
            retries.append([event["task"], event["details"].get("diagnosis", "")[:160]])
        if op == "finish" and event["details"].get("since"):
            phase = phases["implementation"]
            phase["runs"] += 1
            phase["seconds"] += max(0, (datetime.fromisoformat(event["at"]) -
                                         datetime.fromisoformat(event["details"]["since"])).total_seconds())
        if op in ("review", "evaluate", "start", "checkpoint"):
            phase = phases[{"review":"review", "evaluate":"evaluation", "start":"planning",
                            "checkpoint":"delivery"}[op]]
            phase["runs"] += 1
        if op == "usage":
            data = event["usage"]
            if data["seconds"] is not None:
                phases[data["phase"]]["reported_seconds"] = round(
                    phases[data["phase"]].get("reported_seconds", 0) + data["seconds"], 3)
            if data["tokens"] is not None:
                tokens[data["phase"]] += data["tokens"]
        if event.get("verified"):
            last = {"at": event["at"], "snapshot": event["verified"]}
    for name, counts in phases.items():
        counts["seconds"] = round(counts["seconds"], 3) if counts["runs"] and name in (
            "tests", "browser", "implementation") else None
    return dict(phases=phases, executed=dict(executions), reused=dict(reused),
                nonzero_or_blocked=dict(misses), retries=retries[-5:], retry_count=len(retries),
                host_reported_tokens=dict(tokens) or None, last_verified=last)
