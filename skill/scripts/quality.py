"""Evidence rules for RStack v2. Local checks only, no model or network calls."""
from pathlib import Path
import hashlib
import json
import re
import struct
import unicodedata
import zlib

PROFILES = {"feature", "bug", "ui", "api", "data", "ai", "performance", "refactor", "infra"}
PARSERS = {"unittest", "pytest", "node", "summary", "exit"}


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def identity(actor):
    ensure(isinstance(actor, str) and actor.isprintable(), "Invalid actor.")
    return " ".join(unicodedata.normalize("NFKC", actor).casefold().split())


def describe(value):
    ensure(isinstance(value, str) and 8 <= len(value.strip()) <= 3000
           and not re.match(r"(?i)^(?:TODO\b|TBD\b|placeholder\b|fill in\b)", value.strip()),
           "Supply a concrete description, free of placeholders.")


def validate_plan(p):
    q = p["quality"]
    ensure(isinstance(q, dict) and set(q) == {"profiles","contract","alternatives","choice","negative","rollback"},
           "Quality plan requires profiles, contract, alternatives, choice, negative, rollback.")
    profiles = q["profiles"]
    ensure(isinstance(profiles,list) and profiles and set(profiles) <= PROFILES, "Unknown or missing workflow profile.")
    for key in ("contract","choice","negative","rollback"):
        describe(q[key])
    options = q["alternatives"]
    ensure(isinstance(options,list) and len(options) >= 2, "Compare at least two approaches.")
    for option in options:
        describe(option)
    ensure(len({identity(v) for v in options}) == len(options), "Alternatives must differ.")
    covered = set()
    for c in p["checks"].values():
        parser = c["proof"]
        ensure(parser in PARSERS, "Use unittest, pytest, node, summary or exit.")
        ensure(type(c["min_pass"]) is int and 0 <= c["min_pass"] <= 10**8, "Invalid minimum pass count.")
        ensure((parser == "exit") == (c["min_pass"] == 0), "Tests need min_pass >= 1. Auxiliary exit checks use 0.")
        if parser != "exit":
            covered.update(c["covers"])
    ensure(covered == set(p["criteria"]), "Build or exit checks cannot be the only evidence for a criterion.")


def count(pattern, text):
    hits = re.findall(pattern, text, re.MULTILINE)
    ensure(len(hits) == 1, "Expected one test summary. Split suites or use a summary adapter.")
    return int(hits[0])


def results(parser, raw):
    """Reject ambiguous output. Each process represents one suite."""
    text = re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", raw).replace("\r","")
    if parser == "unittest":
        total = count(r"^Ran (\d+) tests? in ", text)
        matches = re.findall(r"^(OK|FAILED)(?: \(([^)]*)\))?\s*$", text, re.M)
        ensure(len(matches)==1, "Missing or ambiguous unittest summary.")
        outcome, detail = matches[0]
        fields = {k:int(v) for k,v in re.findall(r"([\w ]+?)=(\d+)", detail)}
        skipped = fields.get("skipped",0)
        failed = sum(fields.values()) - skipped
        if outcome == "FAILED":
            failed = max(failed, 1)
        passed = max(0,total-skipped-failed)
    elif parser == "node":
        passed = count(r"^# pass (\d+)\s*$",text)
        failed = count(r"^# fail (\d+)\s*$",text) + count(r"^# cancelled (\d+)\s*$",text)
        skipped = count(r"^# skipped (\d+)\s*$",text) + count(r"^# todo (\d+)\s*$",text)
        ensure(count(r"^# tests (\d+)\s*$",text)==passed+failed+skipped,"Inconsistent TAP summary.")
    elif parser == "pytest":
        lines = [line.strip("= ") for line in text.splitlines() if re.search(r"\b(?:passed|failed|skipped|errors?|xfailed|xpassed|deselected)\b.* in [0-9.]+s",line)]
        ensure(len(lines)==1,"Missing or ambiguous pytest summary.")
        fields = {k:int(v) for v,k in re.findall(r"(\d+) (passed|failed|skipped|errors?|xfailed|xpassed|deselected)\b",lines[0])}
        passed = fields.get("passed",0)
        skipped = sum(fields.get(k,0) for k in ("skipped","deselected","xfailed"))
        failed = sum(fields.values())-skipped-passed
    else:
        ensure(parser=="summary","Unsupported proof format.")
        lines = [line[8:] for line in text.splitlines() if line.startswith("RSTACK: ")]
        ensure(len(lines)==1,"Missing or ambiguous RSTACK summary.")
        result = json.loads(lines[0])
        ensure(isinstance(result,dict) and set(result)=={"passed","failed","skipped"}
               and all(type(n) is int and n>=0 for n in result.values()),"Invalid RSTACK summary.")
        passed,failed,skipped = (result[k] for k in ("passed","failed","skipped"))
    return dict(passed=passed, failed=failed, skipped=skipped)


def evaluate_check(c, record, text, prior):
    record["exit_code"] = record["code"]
    if c["proof"] == "exit" or record["code"] is None:
        return
    try:
        stats = results(c["proof"], text)
    except (ValueError, TypeError) as exc:
        record.update(code=record["code"] or 1, reason="Unverified test output: "+str(exc))
        return
    record.update(stats)
    floor = max(c["min_pass"], prior.get("passed",0))
    if stats["failed"] or stats["skipped"] or stats["passed"] < floor:
        record.update(code=record["code"] or 1,
                      reason=f"Require at least {floor} passes, no failures, skips or pending cases.")


def png(path, device):
    """Check file format, chunk checksums and dimensions. Human review still needed."""
    ensure(path.is_file() and not path.is_symlink() and path.resolve()==path
           and 32 <= path.stat().st_size <= 25_000_000, f"Missing, linked or oversized {device} PNG.")
    data = path.read_bytes()
    ensure(data.startswith(b"\x89PNG\r\n\x1a\n"),"Expected PNG.")
    offset = 8
    chunks = []
    while offset < len(data):
        ensure(offset+12 <= len(data), "Truncated image.")
        length = int.from_bytes(data[offset:offset+4],"big")
        end = offset+8+length
        tag = data[offset+4:offset+8]
        ensure(end+4<=len(data) and zlib.crc32(data[offset+4:end])==int.from_bytes(data[end:end+4],"big"),
               "Corrupt screenshot.")
        chunks.append(tag)
        offset = end+4
    ensure(chunks and chunks[0]==b"IHDR" and b"IDAT" in chunks and chunks[-1]==b"IEND"
           and data[8:12]==b"\0\0\0\r","Incomplete PNG.")
    w,h = struct.unpack(">II",data[16:24])
    ensure(320<=w<=600 if device=="mobile" else 1024<=w<=4096,"Capture CSS pixels, mobile 320–600 and desktop 1024–4096.")
    ensure(400<=h<=30000, "Capture the visible UI at a usable height.")
    return dict(width=w,height=h,sha256=hashlib.sha256(data).hexdigest())


def screens(state, ticket):
    ensure(re.fullmatch(r"[0-9a-f]{32}",ticket), "Invalid screenshot ticket.")
    return {d:png(state/"evidence"/ticket/(d+".png"),d) for d in ("mobile","desktop")}


def stale_artifacts(s,state):
    r = s.get("refinement") or {}
    if "screens" not in r:
        return False
    try:
        return r["screens"]!=screens(state,r["ticket"])
    except (OSError,ValueError):
        return True


def validate_refinement(s,data,state):
    required={"ticket","simplification","failure_case","regression","remaining"}
    profiles=s["plan"]["quality"]["profiles"]
    for profile, names in {
        "ui":{"direction","originality","mobile","desktop","keyboard","iteration"},
        "api":{"authorization","compatibility"},
        "data":{"integrity","recovery"},
        "ai":{"dataset","metrics","uncertainty"},
        "performance":{"measurement","tradeoffs"},
        "infra":{"target","rollback_check"},
        "refactor":{"behavior_comparison"},
        "bug":{"root_cause","before_after"}
    }.items():
        if profile in profiles:
            required.update(names)
    ensure(set(data)==required,"Refinement fields required: "+", ".join(sorted(required)))
    ensure(data["ticket"]==s["round"],"Stale refinement ticket.")
    for key in required-{"ticket"}:
        describe(data[key])
    ensure(len({identity(data[k]) for k in required-{"ticket"}})==len(required)-1,
           "Use distinct concrete observations.")
    if "ui" in profiles:
        data["screens"]=screens(state,data["ticket"])
    return data


def discover(files):
    """List candidate tooling without executing any project command."""
    manifests = {"package.json","pyproject.toml","pytest.ini","Cargo.toml","go.mod","Makefile","pom.xml","build.gradle","requirements.txt"}
    result = {}
    for key in sorted(files):
        p = Path(key)
        if p.name not in manifests or p.is_symlink():
            continue
        result[key] = []
        if p.name=="package.json" and p.stat().st_size<1_000_000:
            try:
                scripts = json.loads(p.read_text(encoding="utf-8-sig")).get("scripts",{})
                result[key] = sorted(k for k in scripts if re.fullmatch(r"[\w:-]+",k)
                                     and re.search("test|lint|type|check|build|e2e",k,re.I))
            except (ValueError,TypeError,AttributeError):
                result[key] = ["inspect manually"]
    return {"candidate_manifests":result,"profiles":sorted(PROFILES),"proof_formats":sorted(PARSERS),
            "next":"Inspect relevant scripts, dependencies and test assertions before choosing checks."}
