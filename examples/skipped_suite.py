"""Demonstrate the difference between a command exit and behavioral evidence."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

CONTROLLER = Path(__file__).resolve().parents[1] / "skill/scripts/rstack.py"


def main():
    with tempfile.TemporaryDirectory() as work:
        def run(*args, expected=0):
            cmd = [sys.executable, str(CONTROLLER), *args]
            result = subprocess.run(cmd, cwd=work, text=True, stdout=subprocess.PIPE)
            if result.returncode != expected:
                raise RuntimeError(f"Unexpected return code for {args[0]}: {result.returncode}")
            return json.loads(result.stdout)

        subprocess.run(["git", "init", "-q"], cwd=work, check=True)
        run("prepare")
        plan = dict(
            goal="Verify the shipping calculation",
            risks="A missing fixture may skip the only behavioral check",
            constraints="Use a temporary project with no remote calls",
            quality=dict(profiles=["feature"], contract="A local shipment costs 50 cents",
                         alternatives=["Use an offline fixture", "Use a live shipping service"],
                         choice="Use an isolated offline fixture to exercise the gate",
                         negative="A skipped assertion cannot prove correctness",
                         rollback="Remove the temporary project after the demonstration"),
            criteria={"C1": "Local shipping costs 50 cents"},
            tasks={"A": dict(role="test", output="Add a shipping regression check",
                             deps=[], paths=["shipping.py"], covers=["C1"])},
            checks={"suite": dict(argv=[sys.executable,"-B","shipping.py"],proof="unittest",
                                  min_pass=1,covers=["C1"])})
        base = Path(work)
        (base / ".rstack/plan.json").write_text(json.dumps(plan), encoding="utf-8")
        key = run("start", ".rstack/plan.json")["hash"]
        run("dispatch")
        (base/"shipping.py").write_text(
            'import unittest\nclass Shipping(unittest.TestCase):\n'
            '    @unittest.skip("offline fixture unavailable")\n'
            '    def test_local(self): self.fail("fixture missing")\n'
            'unittest.main()\n', encoding="utf-8")
        run("finish","A","parent","Installed a deliberate skip for the demo")
        result = run("verify","--approve",key,expected=1)["suite"]
        status = run("report",expected=1)["status"]
        observed = (result["exit_code"],result["passed"],result["skipped"],status)
        print("Runner exit %s | %s passed | %s skipped | RStack %s" % observed)
        if observed != (0,0,1,"FAILED"):
            raise RuntimeError("Unexpected verification result")
        print("Demo passed. RStack rejected the skipped suite.")


if __name__ == "__main__":
    main()
