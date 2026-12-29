"""RStack 2.1 for local Codex. Install with Python 3.11 or newer and Git.
Run with no arguments to see the available actions. No network calls during setup.
"""
from pathlib import Path
import argparse
import shutil
import sys
if sys.version_info < (3, 11):
    sys.exit("RStack needs Python 3.11 or newer. Please upgrade Python and try again.")

import tomllib
import hashlib
import os

LEGACY = {".agents/skills/rstack/SKILL.md": "18f53c5747f6b0804131a5913d9009b2efb31dd6d9467ea9bbefad64a4555dab", ".agents/skills/rstack/agents/openai.yaml": "a3a90ebdddf3f01c1768d6b56f7108c066953890bca4c136e12947bd9e860c53", ".agents/skills/rstack/references/controller.md": "61d2c18f7090b4bb109de131a1cb6b6c2a30a8de938566e22f3d7ce2afa80434", ".agents/skills/rstack/references/delegation.md": "0b9ee8318f233f4578767f09f25eb497a00bd4e84f611e064869105ea9a604ec", ".agents/skills/rstack/references/playbooks.md": "a556d1d1acb8ee85760efb105ff33e65518fc4426ae33868d666138ea0486366", ".agents/skills/rstack/scripts/rstack.py": "177e3d643cf1912d59103b637a59343a20e6640246c5a7f99ec2f11ee5ec542a", ".codex/agents/rstack-explorer.toml": "e22cd0e79e7e446d31e805a54918e8dc51f2213063bdf282ebd917a48440415a", ".codex/agents/rstack-worker.toml": "78dedaf0e8eb077486e194373a0ecc2cc718ed430b2ef4a2e25ca6cdbbbc199c", ".codex/agents/rstack-verifier.toml": "1f69c547139db390deeb43661a9c75f251723a7ec2fd7b6d0801fe2b41c5eb99", ".codex/agents/rstack-reviewer.toml": "21377866bc256330dbadc8b67da1db99a2e83bd513a83ef3eeb411c4f9c128ec", ".codex/agents/rstack-evaluator.toml": "008687f0bd9c3a93eb18f353517dfe511a8944b05c70b07b2124321fc19cd81d"}
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


PREVIOUS_RELEASE = {
    ".agents/skills/rstack/SKILL.md": "442ee54d8995095abc335cd92eebc24aac7913adac8ae64b60204ef00e8f5257",
    ".agents/skills/rstack/scripts/rstack.py": "492ed0b1dace13e575845566971937ba7823f4390707009af307f951c65f4c0d",
    ".agents/skills/rstack/references/controller.md": "96edd30260160d46d8cc63487e2f9f7270b6ff93d3f8def56c8afa3c338ccab9"
}
LOCAL_PREVIEW = {".agents/skills/rstack/scripts/rstack.py": "512ac3ea26236dcd8d3991652f44d292b300f31dc3e8368824bd9613a188e8cd"}


def files():
    """Load only the public runtime and agent profiles from the checkout."""
    payload = {}
    for parent, prefix, patterns in [
        ("skill", ".agents/skills/rstack", ("SKILL.md", "assets/icon.svg", "agents/openai.yaml", "references/*.md", "scripts/*.py")),
        ("agents", ".codex/agents", ("rstack-*.toml",))
    ]:
        source = ROOT / parent
        for pattern in patterns:
            for path in sorted(source.glob(pattern)):
                if path.resolve() != path or not path.is_file():
                    raise ValueError(f"Unexpected source path {path}")
                raw = path.read_text(encoding="utf-8")
                if path.suffix == ".toml":
                    agent = tomllib.loads(raw)
                    if agent["name"] != path.stem.replace("-", "_"):
                        raise ValueError(f"Agent name differs from file name {path}")
                if path.suffix == ".py":
                    compile(raw, str(path), "exec")
                payload[prefix + "/" + path.relative_to(source).as_posix()] = raw.encode("utf-8")
    if len(payload) != 19:
        raise ValueError("Extract the full RStack ZIP before installing. Keep skill/ and agents/ beside install.py.")
    return payload


def atomic_write(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as temp:
        temp.write(data)
        tmp = Path(temp.name)
    try:
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


def apply(base, action):
    base = base.resolve()
    targets = {}
    updates = {}
    for rel, data in files().items():
        dest = base / rel
        if dest.resolve() != dest or dest.is_symlink():
            raise ValueError("Linked install path refused: "+str(dest))
        if dest.exists():
            if dest.is_file() and action=="install" and dest.read_bytes()!=data:
                previous=dest.read_bytes()
                if hashlib.sha256(previous).hexdigest() in (LEGACY.get(rel), PREVIOUS_RELEASE.get(rel), LOCAL_PREVIEW.get(rel)):
                    updates[dest]=(previous,data)
                    continue
            if not dest.is_file() or dest.read_bytes() != data:
                raise ValueError("Existing file differs. Nothing changed. Inspect "+str(dest))
            if action == "uninstall":
                targets[dest] = data
        else:
            if action == "check":
                raise ValueError("Missing "+str(dest))
            if action == "install":
                targets[dest] = data
    if action == "install":
        created = []
        replaced = []
        try:
            for dest, data in targets.items():
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open("xb") as f:
                    created.append(dest)
                    f.write(data)
            for dest,(previous,data) in updates.items():
                if dest.is_symlink() or dest.read_bytes()!=previous:
                    raise ValueError("File changed during installation")
                atomic_write(dest,data)
                replaced.append(dest)
            for rel,data in files().items():
                if (base/rel).read_bytes() != data:
                    raise ValueError("Post-install comparison failed.")
        except Exception:
            for dest in reversed(replaced):
                previous,data = updates[dest]
                if dest.is_file() and dest.read_bytes()==data:
                    atomic_write(dest,previous)
            for dest in created:
                if dest.exists() and dest.read_bytes() == targets[dest]:
                    dest.unlink()
            raise
    elif action == "uninstall":
        for dest,data in targets.items():
            if dest.read_bytes()==data:
                dest.unlink()
        for parent in sorted({d.parent for d in targets} | {base/".agents/skills/rstack"},
                             key=lambda path:len(path.parts),reverse=True):
            if parent.is_relative_to(base/".agents/skills/rstack") and parent.is_dir() and not any(parent.iterdir()):
                parent.rmdir()
    return len(targets)+len(updates)


class SetupTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.home = Path(d.name).resolve()
        (self.home/".codex").mkdir()
        (self.home/".codex/config.toml").write_text("# keep")
        (self.home/"AGENTS.md").write_text("keep")

    def test_preserve_and_reverse(self):
        count = apply(self.home,"install")
        self.assertEqual(count,len(files()))
        self.assertEqual(apply(self.home,"install"),0)
        self.assertEqual(apply(self.home,"check"),0)
        self.assertEqual(apply(self.home,"uninstall"),count)
        self.assertFalse((self.home/".agents/skills/rstack").exists())
        self.assertEqual((self.home/".codex/config.toml").read_text(),"# keep")
        self.assertEqual((self.home/"AGENTS.md").read_text(),"keep")

    def test_refuse_conflict(self):
        path = self.home/".codex/agents/rstack-worker.toml"
        path.parent.mkdir(parents=True)
        path.write_text("keep")
        with self.assertRaises(ValueError):
            apply(self.home,"install")
        self.assertFalse((self.home/".agents").exists())
        self.assertEqual(path.read_text(),"keep")

    def test_preserve_local_edits(self):
        apply(self.home,"install")
        path = self.home/".agents/skills/rstack/SKILL.md"
        path.write_text("local")
        with self.assertRaises(ValueError):
            apply(self.home,"uninstall")
        self.assertEqual(path.read_text(),"local")


    def test_upgrade_known_only(self):
        apply(self.home,"install")
        rel=".agents/skills/rstack/SKILL.md"
        path=self.home/rel
        original=path.read_bytes()
        path.write_bytes(b"known previous")
        from unittest.mock import patch
        with patch.dict(LEGACY,{rel:hashlib.sha256(path.read_bytes()).hexdigest()}):
            self.assertEqual(apply(self.home,"install"),1)
        self.assertEqual(path.read_bytes(),original)

    def test_local_edits_block_upgrade(self):
        apply(self.home,"install")
        path=self.home/".agents/skills/rstack/SKILL.md"
        path.write_text("custom skill")
        with self.assertRaises(ValueError):
            apply(self.home,"install")
        self.assertEqual(path.read_text(),"custom skill")



def run():
    global CONTROLLER
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("install","check","selftest","uninstall","list"),nargs="?",default="list")
    parser.add_argument("--project",type=Path,help="Use one project directory instead of your home folder.")
    opts=parser.parse_args()
    base=opts.project or Path.home()
    if opts.action=="list":
        parser.print_help()
        print("Files under",base)
        print(*files(),sep="\n")
        return 0
    if opts.action=="selftest":
        if not shutil.which("git"):
            raise ValueError("Git must be on PATH.")
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder)
            apply(base,"install")
            CONTROLLER=base/".agents/skills/rstack/scripts/rstack.py"
            from tests import test_efficiency, test_workflow
            test_efficiency.CLI = CONTROLLER
            test_workflow.CONTROLLER = CONTROLLER
            suite = unittest.TestSuite([
                unittest.defaultTestLoader.loadTestsFromTestCase(SetupTests),
                unittest.defaultTestLoader.loadTestsFromModule(test_workflow),
                unittest.defaultTestLoader.loadTestsFromModule(test_efficiency)
            ])
            return int(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    if not base.is_dir():
        raise ValueError("Choose an existing directory.")
    if opts.action == "install" and not shutil.which("git"):
        raise ValueError("Install Git from https://git-scm.com/downloads and reopen your terminal.")
    n=apply(base,opts.action)
    print(f"{opts.action} OK. {n} files changed under {base.resolve()}.")
    if opts.action!="uninstall":
        print("Start a new Codex conversation in a Git project and type $rstack followed by your requirement.")
        print("Python:",sys.version.split()[0],"Git:",shutil.which("git") or "not found","Codex CLI:",shutil.which("codex") or "not found (desktop may still be available)")
    return 0


if __name__=="__main__":
    try:
        sys.exit(run())
    except (OSError,ValueError) as exc:
        print("Setup stopped:",exc,file=sys.stderr)
        sys.exit(2)
