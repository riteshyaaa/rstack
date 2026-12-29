"""Exercise the installed CLI in an isolated Git project without a network."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "skill/scripts/rstack.py"


class Workflow(unittest.TestCase):
    def invoke(self, *args, code=0):
        result = subprocess.run([sys.executable, str(CLI), *args], cwd=self.root,
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout[:500])
        self.assertNotIn("large diagnostic", result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.env = dict(os.environ, RSTACK_TEST_FLAG="initial")
        self.root = Path(temp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.invoke("prepare")
        for name in ("hi", "en", "audio", "README.md", "other"):
            (self.root / name).write_text("original")
        (self.root / "suite.py").write_text(
            "import sys, pathlib, unittest\n"
            "class Demo(unittest.TestCase):\n"
            " def test_audio(self):\n"
            "  print('large diagnostic' * 500)\n"
            "  self.assertNotEqual(pathlib.Path(sys.argv[1]).read_text(), 'fail')\n"
            "unittest.main(argv=['suite.py'])\n")
        plan = dict(goal="Exercise audio", risks="Shared file changes", constraints="Offline only",
                    criteria={"C":"Check sample"},
                    quality=dict(profiles=["feature"], contract="Accept valid inputs",
                                 alternatives=["Local engines", "External services"], choice="Local engines",
                                 negative="Reject empty input", rollback="Restore old build"),
                    tasks={"audio":dict(role="worker", output="Check samples", deps=[],
                                        paths=["hi","en","audio"], covers=["C"])},
                    checks={name:dict(argv=[sys.executable,"suite.py",name], covers=["C"],
                                      proof="unittest", min_pass=1,
                                      reuse=dict(inputs=[name,"audio","suite.py"], env=["RSTACK_TEST_FLAG"],
                                                 runtime="python-local")) for name in ("hi","en")})
        (self.root / ".rstack/plan.json").write_text(json.dumps(plan))
        start = self.invoke("start", ".rstack/plan.json")
        self.assertEqual(start["workers"], 1)
        self.approve = ["--approve", start["hash"]]
        self.invoke("dispatch")
        self.invoke("finish","audio","parent","Implemented locally")

    def verify(self, *args, code=0):
        return self.invoke("verify", "--affected", *self.approve, *args, code=code)

    def change(self, name, value="changed"):
        (self.root / name).write_text(value)
        self.invoke("reconcile", "Inspected change to " + name)

    def test_impact(self):
        self.assertFalse(self.verify()["hi"]["reused"])
        self.change("README.md")
        self.assertTrue(all(r["reused"] for r in self.verify().values()))
        self.change("hi")
        results = self.verify()
        self.assertTrue(results["en"]["reused"])
        self.assertFalse(results["hi"]["reused"])
        for path in ("audio","other","suite.py"):
            self.change(path, (self.root / path).read_text() + "\n")
            self.assertTrue(all(not r["reused"] for r in self.verify().values()))
        self.env["RSTACK_TEST_FLAG"] = "new"
        self.assertEqual(set(self.invoke("resume")["stale_checks"]), {"hi","en"})
        self.assertTrue(all(not r["reused"] for r in self.verify().values()))
        self.assertFalse(self.invoke("verify", *self.approve)["hi"]["reused"])

    def test_resume_and_failures(self):
        self.invoke("verify","hi",*self.approve)
        self.assertTrue(self.verify()["hi"]["reused"])
        self.invoke("checkpoint","--done","Checked both engines","--next","Inspect results")
        self.invoke("usage","planning","--seconds","12")
        self.invoke("report","--brief",code=1)
        summary = self.invoke("resume")
        self.assertTrue(summary["checkpoint"]["current"])
        self.assertIsNone(summary["work"]["host_reported_tokens"])
        self.assertEqual(summary["work"]["executed"], {"hi":1,"en":1})
        self.verify()
        self.assertEqual(self.invoke("resume")["ticket"], summary["ticket"])
        self.change("hi","fail")
        self.assertFalse(self.invoke("resume")["checkpoint"]["current"])
        for _ in range(2):
            self.assertFalse(self.verify(code=1)["hi"]["reused"])
        self.invoke("retry","audio","Investigate failing Hindi fixture")
        self.invoke("dispatch")
        (self.root / "hi").write_text("fixed")
        self.invoke("finish","audio","parent","Fixed Hindi fixture")
        self.assertTrue(self.verify()["en"]["reused"])
        work = self.invoke("summary")["work"]
        self.assertEqual(work["retry_count"], 1)
        self.assertEqual(work["nonzero_or_blocked"], {"hi":2})
        self.invoke("usage", "review", "--tokens", "125")
        self.assertEqual(self.invoke("summary")["work"]["host_reported_tokens"], {"review":125})

    def test_fresh_only_and_drift(self):
        plan_path = self.root / ".rstack/plan.json"
        plan = json.loads(plan_path.read_text())
        del plan["checks"]["hi"]["reuse"]
        plan["checks"]["hi"]["phase"] = "browser"
        plan_path.write_text(json.dumps(plan))
        start = self.invoke("start",".rstack/plan.json","--archive")
        self.approve = ["--approve", start["hash"]]
        self.invoke("dispatch")
        self.invoke("finish","audio","parent","Completed the example")
        self.verify()
        again = self.verify()
        self.assertFalse(again["hi"]["reused"])
        self.assertTrue(again["en"]["reused"])
        self.assertEqual(self.invoke("summary")["work"]["phases"]["browser"]["runs"],2)
        (self.root / "hi").write_text("unreviewed")
        self.verify(code=2)
        self.assertEqual(self.invoke("resume")["status"],"BLOCKED")


if __name__ == "__main__":
    unittest.main()
