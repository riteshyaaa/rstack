import tempfile
import unittest
import subprocess
import json
import sys
from pathlib import Path

CONTROLLER = Path(__file__).resolve().parents[1] / "skill/scripts/rstack.py"

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        subprocess.run(["git","init","-q"],cwd=self.base,check=True)
        self.write("fix.py",'print(42); print(\'RSTACK: {"passed":1,"skipped":0,"failed":0}\')')
        self.plan = dict(goal="Correct totals",constraints="Stable API",risks="Rounding",
                         quality=dict(profiles=["feature"], contract="Return a total in cents", alternatives=["Compute directly","Use a separate worker"],
                                      choice="Compute directly to avoid extra I/O", negative="Reject malformed invoices", rollback="Restore old handler"),
                         criteria={"C":"Print 42"},tasks={"A":self.task("fix.py")},
                         checks={"test":dict(argv=[sys.executable,"fix.py"],covers=["C"],proof="summary",min_pass=1)})
        self.call("prepare")

    def task(self,path,*deps):
        return dict(role="worker",output="Fix totals",deps=list(deps),paths=[path],covers=["C"])

    def write(self,path,data):
        (self.base/path).write_text(data if isinstance(data,str) else json.dumps(data),encoding="utf8")

    def call(self,*args,rc=0):
        result=subprocess.run([sys.executable,str(CONTROLLER),*args],cwd=self.base,capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,rc,(args,result.stdout,result.stderr))
        self.assertNotIn('File "'+str(CONTROLLER)+'", line',result.stderr)
        return result.stderr if rc==2 else json.loads(result.stdout)

    def start(self,*args,rc=0):
        self.write(".rstack/p",self.plan)
        res=self.call("start",".rstack/p",*args,rc=rc)
        if rc==0:
            self.h=res["hash"]

    def finish(self):
        self.call("dispatch")
        self.call("finish","A","worker","implemented")

    def work(self):
        self.start()
        self.finish()

    def verify(self,rc=0,*extra):
        return self.call("verify","--approve",self.h,*extra,rc=rc)

    def refine(self,rc=0,**more):
        data = dict(ticket=self.call("status")["ticket"], simplification="Kept one calculation",
                    failure_case="Checked missing line items",regression="Inspected the 42 cent example",
                    remaining="External billing excluded")
        data.update(more)
        self.write(".rstack/ref",data)
        return self.call("refine",".rstack/ref",rc=rc)

    def assess(self,role,actor,rc=0,**fields):
        if role=="review" and not self.call("status")["refinement"] and self.call("status")["checks"]:
            self.refine()
        item=dict(ticket=self.call("status")["ticket"],actor=actor,independent=True,verdict="PASS",findings=[],
                  evidence={"C":dict(check="test",observation="Printed 42",verdict="PASS")})
        item.update(fields)
        self.write(".rstack/j",item)
        return self.call(role,".rstack/j",rc=rc)

    def complete(self):
        self.work()
        self.verify()
        self.assess("review","reviewer")
        self.assess("evaluate","evaluator")

    def test_complete_and_resume(self):
        self.complete()
        self.assertEqual(self.call("report")["status"],"COMPLETE")
        self.assertEqual(self.call("history")[-1]["operation"],"evaluate")

    def test_baseline_is_not_verification(self):
        self.start()
        self.call("baseline","--approve",self.h)
        self.finish()
        self.assess("review","reviewer",2)

    def test_cycles(self):
        self.plan["tasks"]["A"]["deps"]=["A"]
        self.start(rc=2)

    def test_unknown_dependency(self):
        self.plan["tasks"]["A"]["deps"]=["missing"]
        self.start(rc=2)

    def test_criterion_coverage(self):
        self.plan["criteria"]["D"]="Another requirement"
        self.start(rc=2)

    def test_conflicts_and_dependency_order(self):
        self.plan["tasks"].update(B=self.task("src"),C=self.task("src/lib"),D=self.task("docs","A"))
        self.start("--workers","2")
        self.assertEqual(set(self.call("dispatch")),{"A","B"})
        self.call("finish","A","a","ok")
        self.call("dispatch",rc=2)
        self.call("finish","B","b","ok")
        self.assertEqual(set(self.call("dispatch")),{"C","D"})

    def test_parallel_cap(self):
        self.plan["tasks"].update({f"Job{i}":self.task(f"file{i}") for i in range(6)})
        self.start("--workers","4")
        self.assertEqual(len(self.call("dispatch")),4)

    def test_path_escape(self):
        for path in ("../other","a/../../b","/etc","a\\b","C:/file",".git/config",".rstack/runs.db","*"):
            self.plan["tasks"]["A"]["paths"]=[path]
            self.start(rc=2)

    def test_out_of_scope_edit(self):
        self.start()
        self.call("dispatch")
        self.write("other","user")
        self.call("finish","A","w","ok")
        self.assertEqual(self.call("report",rc=1)["issues"],["other"])
        self.verify(2)
        self.call("reconcile","Confirmed user edit")
        self.verify()
        self.assertEqual((self.base/"other").read_text(),"user")

    def test_post_review_change(self):
        self.complete()
        self.write("fix.py","print(1)")
        self.assertEqual(self.call("report",rc=1)["status"],"BLOCKED")
        self.call("reconcile","Reviewed drift")
        self.assertEqual(self.call("status")["assessments"],{})

    def test_failure_and_retry(self):
        self.write("fix.py","raise SystemExit(7)")
        self.work()
        self.assertEqual(self.verify(1)["test"]["code"],7)
        self.assertEqual(self.call("report",rc=1)["status"],"FAILED")
        self.call("retry","A","incorrect output")
        self.call("dispatch")
        self.write("fix.py",'print(42); print(\'RSTACK: {"passed":1,"skipped":0,"failed":0}\')')
        self.call("finish","A","worker","correct output")
        self.verify()

    def test_missing_command(self):
        self.plan["checks"]["test"]["argv"]=["nonexistent-rstack-command-8132"]
        self.work()
        self.verify(1)
        self.assertEqual(self.call("report",rc=1)["status"],"BLOCKED")

    def test_timeout(self):
        self.write("fix.py","import time; time.sleep(10)")
        self.work()
        self.verify(1,"--timeout","1")
        self.assertEqual(self.call("status")["status"],"BLOCKED")

    def test_check_writes_file(self):
        self.write("fix.py","open('sideeffect','w').close()")
        self.work()
        self.verify(1)
        self.assertIn("sideeffect",self.call("status")["issues"])

    def test_retry_limit(self):
        self.work()
        for i in range(3):
            self.call("retry","A",str(i))
            self.call("dispatch")
            self.call("finish","A","w","blocked","--state","BLOCKED")
        self.call("retry","A","again",rc=2)

    def test_downstream_reset(self):
        self.plan["tasks"]["B"]=self.task("b","A")
        self.work()
        self.call("dispatch")
        self.call("finish","B","b","ok")
        self.assertEqual(self.call("retry","A","contract change"),["A","B"])
        self.assertEqual(list(self.call("dispatch")),["A"])

    def test_hash_and_frozen_plan(self):
        self.work()
        self.call("verify","--approve","wrong",rc=2)
        self.write(".rstack/p",{})
        self.verify()

    def test_reject_stale_review(self):
        self.work()
        self.verify()
        self.refine()
        ticket=self.call("status")["ticket"]
        self.verify()
        self.assess("review","reviewer",2,ticket=ticket)

    def test_independence_and_findings(self):
        self.work()
        self.verify()
        self.assess("review","worker",2)
        self.assess("review","different",2,findings=[dict(severity="high",detail="regression")])
        self.assess("review","different",2,evidence={})
        self.assess("review","different")
        self.assess("evaluate","different",2)

    def test_non_independent(self):
        self.work()
        self.verify()
        self.assess("review","parent",independent=False)
        self.assess("evaluate","parent",independent=False)
        self.assertEqual(self.call("report",rc=1)["status"],"PARTIAL")

    def test_failed_assessment(self):
        self.work()
        self.verify()
        self.assess("review","other",verdict="FAIL")
        self.assertEqual(self.call("report",rc=1)["status"],"FAILED")
        self.assess("evaluate","different",2)

    def test_lessons_archive(self):
        self.complete()
        self.write(".rstack/l",dict(context="Example",cause="Missing check",rule="Test output",scope="fix",check="test"))
        self.call("learn",".rstack/l")
        self.assertEqual(len(self.call("learn",".rstack/l")),1)
        self.call("start",".rstack/p",rc=2)
        self.start("--archive")
        self.assertEqual(len(self.call("lessons")),1)
        self.call("learn",".rstack/l",rc=2)

    def test_secret_filter(self):
        self.plan["goal"]="token=exampleconfidentialvalue"
        self.start(rc=2)

    def test_existing_storage(self):
        self.write(".rstack/.gitignore","user data")
        self.call("prepare",rc=2)

    def test_reject_duplicate_fields(self):
        self.write(".rstack/p",'{"a":1,"a":2}')
        self.call("inspect",".rstack/p",rc=2)

    def test_guard_empty_success(self):
        self.write("fix.py","pass")
        self.work()
        out=self.verify(1)["test"]
        self.assertEqual(out["exit_code"],0)
        self.assertEqual(self.call("status")["status"],"FAILED")

    def test_real_skipped_unittest(self):
        self.write("fix.py",'import unittest\nclass T(unittest.TestCase):\n @unittest.skip("fixture")\n def test_bad(self): pass\nunittest.main()')
        self.plan["checks"]["test"]["proof"]="unittest"
        self.work()
        out=self.verify(1)["test"]
        self.assertEqual((out["exit_code"],out["skipped"],out["passed"]),(0,1,0))

    def test_real_unittest(self):
        self.write("fix.py",'import unittest\nclass T(unittest.TestCase):\n def test_ok(self): self.assertEqual(6*7,42)\nunittest.main()')
        self.plan["checks"]["test"]["proof"]="unittest"
        self.complete()
        self.assertEqual(self.call("report")["checks"]["test"]["passed"],1)

    def test_pytest_summary_fixture(self):
        self.write("fix.py",'print("======= 5 passed in 0.21s ========")')
        self.plan["checks"]["test"]["proof"]="pytest"
        self.work()
        self.assertEqual(self.verify()["test"]["passed"],5)

    def test_node_summary_fixture(self):
        self.write("fix.py", 'print("# tests 1\\n# pass 1\\n# fail 0\\n# cancelled 0\\n# skipped 0\\n# todo 0")')
        self.plan["checks"]["test"]["proof"]="node"
        self.work()
        self.assertEqual(self.verify()["test"]["passed"],1)

    def test_drop_passes(self):
        self.write("fix.py",'print("7 passed in 0.10s")')
        self.plan["checks"]["test"]["proof"]="pytest"
        self.start()
        self.call("baseline","--approve",self.h)
        self.call("dispatch")
        self.write("fix.py",'print("1 passed in 0.10s")')
        self.call("finish","A","worker","changed")
        self.verify(1)

    def test_exit_only(self):
        self.plan["checks"]["test"].update(proof="exit",min_pass=0)
        self.start(rc=2)

    def test_choose_different_alternatives(self):
        self.plan["quality"]["alternatives"]=["Option alpha","  OPTION alpha"]
        self.start(rc=2)

    def test_blank_quality(self):
        self.plan["quality"]["negative"]="TODO"
        self.start(rc=2)

    def test_assessment_without_refinement(self):
        self.work()
        self.verify()
        self.write(".rstack/no",{})
        self.assertIn("refinement",self.call("review",".rstack/no",rc=2))

    def test_assessment_cannot_overwrite(self):
        self.work()
        self.verify()
        self.assess("review","agent",verdict="FAIL")
        self.assess("review","other",2)
        self.assertEqual(self.call("report",rc=1)["status"],"FAILED")

    def test_normalize_id(self):
        self.work()
        self.verify()
        self.assess("review"," Worker ",2)
        self.assess("review","ＷＯＲＫＥＲ",2)

    def test_priority_survives_storage(self):
        self.plan["tasks"]={"Z":self.task("src"),"A":self.task("src/app")}
        self.start()
        self.assertEqual(list(self.call("dispatch")),["Z"])

    def test_discover(self):
        self.write("package.json",{"scripts":{"lint":"secret argument","build":"do nothing","random":"private"}})
        result=self.call("discover")
        self.assertEqual(result["candidate_manifests"]["package.json"],["build","lint"])

    def test_bug_without_repro(self):
        self.plan["quality"]["profiles"]=["bug"]
        self.work()
        self.verify()
        self.assertIn("reproduce",self.refine(2))

    def test_bug_with_repro(self):
        self.plan["quality"]["profiles"]=["bug"]
        self.plan["checks"]["test"]["proof"]="unittest"
        self.write("fix.py","def total(): return 41")
        self.write("test_fix.py",'import unittest\nfrom fix import total\nclass T(unittest.TestCase):\n def test_sum(self): self.assertEqual(total(),42)\nunittest.main()')
        self.plan["checks"]["test"]["argv"]=[sys.executable,"-B","test_fix.py"]
        self.start()
        self.call("reproduce","test","--approve",self.h,"--protect","test_fix.py")
        self.call("dispatch")
        self.write("fix.py","def total(): return 42")
        self.call("finish","A","worker","corrected")
        self.verify()
        self.refine(root_cause="Incorrect total calculation",before_after="One failure now passes")
        self.write("test_fix.py",(self.base/"test_fix.py").read_text().replace("total(),42","42,42"))
        self.call("reconcile","Investigate modified test")
        result=self.verify(1)
        self.assertEqual(result["test"]["changed_tests"],["test_fix.py"])

    def test_ui_missing_screens(self):
        self.plan["quality"]["profiles"]=["ui"]
        self.work()
        self.verify()
        self.assertIn("PNG",self.refine(2,direction="Editorial layout",originality="Invoice typography anchors totals",
                 mobile="Total fits a narrow phone",desktop="Items occupy a separate column",
                 keyboard="Tab order follows content",iteration="Increased label contrast"))

    def test_ui_artifacts(self):
        import zlib, struct
        def chunk(tag,data):
            return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))
        self.plan["quality"]["profiles"]=["ui"]
        self.work()
        self.verify()
        folder=self.base/".rstack"/"evidence"/self.call("status")["ticket"]
        folder.mkdir(parents=True)
        for device,w in [("desktop",1280),("mobile",390)]:
            png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,600,8,2,0,0,0))
            png+=chunk(b"IDAT",zlib.compress(bytes((3*w+1)*600)))+chunk(b"IEND",b"")
            (folder/(device+".png")).write_bytes(png)
        self.refine(direction="Editorial layout",originality="Invoice typography anchors totals",
                 mobile="Total fits a narrow phone",desktop="Items occupy a separate column",
                 keyboard="Tab order follows content",iteration="Increased label contrast")
        self.assess("review","reviewer")
        self.assess("evaluate","evaluator")
        self.assertEqual(self.call("report")["status"],"COMPLETE")
        (folder/"mobile.png").write_bytes(b"changed")
        self.assertEqual(self.call("report",rc=1)["status"],"BLOCKED")
