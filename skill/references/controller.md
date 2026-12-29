# Controller workflow

In each command replace RS with Python and the absolute path to scripts/rstack.py beside this skill. Use py -3.13 on Windows if available, python3 on Linux or macOS. Run from the target Git root. Use one coordinator. Keep state in .rstack, which prepare creates with its own ignore file. Do not commit it. Inspect existing state before use. An existing unfamiliar folder or DB requires investigation. Only use trusted local state.

1. Run `RS doctor`, `RS discover` and `RS prepare`. For existing work start with `RS resume` and inspect relevant lessons. Use history for unresolved details. Retain any applicable lessons after checking them. Write a sanitized .rstack/plan.json with the fields below. Keep the user's original acceptance conditions intact. Include constraints and non-goals in constraints. Each paths entry is a literal file or directory. Empty paths means no edits. Order tasks by priority. Use stable IDs beginning with a letter. Different tasks can share paths in different waves.
2. Example for an existing Node project with a retry bug. Replace all project-specific values and commands. Every criterion needs a task and an executable check.

```json
{
  "goal":"Prevent a duplicate on retry",
  "constraints":"Keep the API response shape. No production writes.",
  "risks":"Two concurrent requests may race.",
  "criteria":{"C1":"Two retries create one record","C2":"Different requests still work"},
  "quality":{
    "profiles":["bug","api"],
    "contract":"One durable record per tenant and request ID.",
    "alternatives":["Enforce uniqueness in the database","Serialize requests with an application lock"],
    "choice":"Database uniqueness spans multiple processes and survives restarts.",
    "negative":"Concurrent calls with different IDs must not be coalesced.",
    "rollback":"Preserve rows and revert the handler behind a feature switch."
  },
  "tasks":{
    "tests":{"role":"test","output":"Add regression and control cases","deps":[],"paths":["test"],"covers":["C1","C2"]},
    "fix":{"role":"backend","output":"Enforce idempotency","deps":["tests"],"paths":["src"],"covers":["C1","C2"]}
  },
  "checks":{"suite":{"argv":["node","--test","--test-reporter=tap"],"proof":"node","min_pass":2,"covers":["C1","C2"]}}
}
```

3. Run `RS inspect .rstack/plan.json` then `RS start .rstack/plan.json --workers 2`. Limit workers to actual availability. Default one. Increase only for independent work. Use --workers 1 for sequential work. Use --archive only for an intentional new run after checking previous results and closing active tasks. Never reset budgets silently. The database holds a frozen copy. Changes to the source JSON do not update it.
4. Inspect every command, package script, fixture, endpoint and side effect before execution. The plan hash is a confirmation of the inspected command set, not a sandbox or user permission. Supply it yourself for authorized checks. Use a focused baseline before changes where feasible. Use a check ID instead of all to run a subset. Record any unavailable baseline in the handoff. Use direct executables, no shell syntax. On Windows use node with a script path or py, not a .cmd wrapper. For a nested project use the tool's directory option. Keep test artifacts ignored.
5. Run `RS dispatch`. Send the returned assignments to the chosen workers. Run focused checks between tasks. Before unlocking dependents verify the prerequisite's contract. Record each outcome with `RS finish TASK ACTOR "evidence and result"` or append `--state FAILED`, BLOCKED or CANCELLED. Use parent for your own work. After all workers finish, inspect the actual diff. Unexpected paths block progress. Inspect all discrepancies and preserve user work. Run `RS reconcile "reason and inspected paths"` only after resolving them. Reconciliation clears current evidence. If implementation needs changes, run `RS retry TASK "failure and revised hypothesis"` then dispatch again. This reopens dependents. Repeat until integrated.
For bug runs, arrange a separate test-only task and implement the bug fix in a dependent task. After the test wave closes and before the fix, run `RS reproduce suite --protect test/retry.test.js --approve HASH`. Repeat --protect for each relevant test file. The command succeeds only when the selected behavioral check reports an actual failure and exits nonzero. Inspect the output to confirm the intended failure, not a broken fixture, import or setup. Keep the protected files unchanged across the fix. A failed reproduction needs investigation. If impossible, state the blocker.

6. Run `RS verify all --affected --approve HASH --timeout 300` for mapped work. For uncertain impact run fresh without --affected. See [efficient verification](efficiency.md). Timeout is per command. A nonzero code fails, a missing executable or timeout blocks. Inspect actual output. Output is compact by default. Use --verbose only for targeted diagnosis in a private terminal. The DB retains command arguments, outcomes, timings and events. On a failed check, diagnose, retry the responsible task, dispatch and repeat checks. A baseline failure never waives a mandatory check. If required services are unavailable, report the missing evidence. Never replace a failed check with a trivial command.
After verification, get the ticket from `RS resume`. Inspect the diff, simplify safely and test counterexamples. Any edit requires reopening the affected task and reverifying. Save .rstack/refine.json, run `RS refine .rstack/refine.json`, then use the NEW ticket for review. Provide all fields for the chosen profiles below. This example includes bug and api.

```json
{"ticket":"CURRENT","simplification":"Explain the actual simplification decision","failure_case":"Report an observed negative case","regression":"Name a verified unaffected behavior","remaining":"Describe scope limits honestly","root_cause":"Identify the evidenced cause","before_after":"Describe failing and passing observations","authorization":"Identify tested access boundaries","compatibility":"Check the existing response contract"}
```

7. Run `RS resume` for a fresh ticket. Obtain review using the form below. Save sanitized output to .rstack/review.json, run `RS review .rstack/review.json`. Fetch the NEW ticket from status. Request a separate evaluation, save the same form to .rstack/evaluation.json and run `RS evaluate .rstack/evaluation.json`. Each ticket is for one assessment. Use a real agent identity and fresh verdict. If no independent participant is available use parent and false. Evidence must cover every criterion. Verdict choices are PASS, PARTIAL, FAIL and BLOCKED. List unresolved findings with severity critical, high, medium or low and detail. Never turn absent evidence into PASS.

```json
{"ticket":"CURRENT","actor":"ACTUAL_ID","independent":true,"verdict":"PASS","findings":[],"evidence":{"C1":{"check":"suite","observation":"Describe concrete evidence","verdict":"PASS"},"C2":{"check":"suite","observation":"Describe evidence for the control","verdict":"PASS"}}}
```

8. Run `RS report --brief`. Exit 0 requires COMPLETE, 1 means incomplete, 2 means invalid operation. For a reusable verified lesson create .rstack/lesson.json with string fields context, cause, rule, scope and check (a passing check ID), then run `RS learn .rstack/lesson.json`. Read lessons across runs with `RS lessons`. Run report again. Export JSON inside .rstack if needed. For a pause also record any non-obvious next steps, blockers and known risks in .rstack/handoff.md. Do not include secrets in any argument, plan or report.

## Quality formats

- Every behavioral check requires a proof format and positive min_pass. Choose unittest for Python unittest, pytest for a single English pytest summary without deselection, node for node --test --test-reporter=tap, or summary for other tools. Use one suite per command. The last 256 KiB of merged output are parsed in memory. The controller persists counts and an output digest. Unexpected formats, skips, zero passes, counts below the frozen floor or recorded baseline, and inconsistent results fail closed. Do not remove tests to accommodate the parser.
- For summary, build a small adapter that reads actual machine-readable test results, validates the current run, forwards failures and prints one final line like `RSTACK: {"passed":4,"failed":0,"skipped":0}` using computed values. Never hardcode results. Review the adapter independently. For lint, type and build commands, proof exit with min_pass 0 is supplemental and cannot satisfy behavioral evidence alone.
- Start with feature for a general change. Combine profiles as applicable. Always supply ticket, simplification, failure_case, regression and remaining. Add only the fields for selected profiles, with specific, distinct observations.

| Profile | Additional refinement fields |
| --- | --- |
| feature | None |
| bug | root_cause, before_after |
| ui | direction, originality, mobile, desktop, keyboard, iteration |
| api | authorization, compatibility |
| data | integrity, recovery |
| ai | dataset, metrics, uncertainty |
| performance | measurement, tradeoffs |
| infra | target, rollback_check |
| refactor | behavior_comparison |

For ui, capture current CSS-pixel screenshots at .rstack/evidence/TICKET/mobile.png and desktop.png (mobile width 320–600, desktop 1024–4096, height 400–30000). Substitute the current ticket after verify and before refine. Use the live rendered application. Inspect both images. Describe which controls were exercised and the result of your comparison. Reverify if the UI changes. Use fresh screenshots with the new ticket. Screenshots remain private. Never fabricate an image or claim a check you could not run.

Legacy v1 runs remain readable but cannot meet the new completion gates. Inspect status and history, stop any old workers and create a fresh v2 plan using start --archive. Preserve user work. For upgrades during a bug fix, reproduce the original version safely in isolation or report missing evidence.

## Trust limits

The tool checks declared paths across each wave and detects changes to the working files Git lists, including non-ignored untracked files. It does not isolate processes, attribute every write, detect transient changes, prove identity, judge assertion quality, or inspect ignored files, remote state or credentials. Review these separately when relevant. Use a disposable worktree for risky changes. Treat approvals, real agent independence and evidence quality as coordinator responsibilities. No daemon runs between sessions.
