# RStack 2.1 operating guide

Use RS as defined in [controller](controller.md). Inspect the plan and commands before supplying the approval hash. The standard controller gates still apply.

## Map the dependencies before freezing the plan

Each check accepts optional phase (tests or browser) and reuse fields. Omit reuse for anything that needs fresh evidence. Example deterministic unit check inside checks:

```json
{
  "hindi": {
    "argv": ["python", "-m", "unittest", "tests.test_hindi"],
    "covers": ["C1"],
    "proof": "unittest",
    "min_pass": 1,
    "phase": "tests",
    "reuse": {
      "inputs": ["app/hindi", "app/audio", "tests/test_hindi.py", "tests/helpers", "requirements.lock"],
      "env": ["ASR_DEVICE"],
      "runtime": "python313-lock-v1"
    }
  }
}
```

Declare all transitive inputs, test helpers, fixtures, generated source, schemas and configuration. Use project-relative literal paths. Give English its own source and test paths and list app/audio in both. Every file outside mapped paths affects all checks except README.md and Markdown under docs/. List those explicitly if used. Declaring reuse asserts these defaults and the mapping are safe. A path mapped to just one check is considered independent of the others. A common parent directory can be used for conservative coverage.

Use public runtime revision labels and non-sensitive environment variable names. Environment values contribute to a digest. Include actual dependency lockfiles. Installed dependencies, ignored files, remote data, clocks, native devices and model weights can change independently of Git. Leave reuse off for checks depending on untracked runtime state. Require fresh evidence for live integrations, timing, security and privacy boundaries, migrations, flaky checks, visual review and uncertain dependencies. Browser phase, exit-only commands and reproduced failures require fresh execution.

## Run and recover

- RS resume shows the next action, task states, drift, pending checks, current ticket and reasons for the next verification. Follow current user instructions. Confirm any active worker before reclaiming work. Checkpoint text is advisory.
- RS verify all --affected --approve HASH executes required checks and reuses eligible passes in this frozen run. RS verify NAME --approve HASH forces a fresh focused result. RS verify all --approve HASH forces full execution when impact is unclear. Baselines and reproduction always execute. Archive starts fresh. Updating the plan file alone cannot modify the frozen plan.
- Successful cached results retain their source snapshot. A changed source, shared input, unknown file, executable, selected environment or baseline invalidates matching evidence. Failed checks cannot supply a pass. Inspect the stated reason. Use --verbose for a single failing check only after inspecting potential output sensitivity. No raw logs are stored by the controller.
- RS checkpoint --done "Created nine local commits" --next "Confirm the remote branch and push if still pending" stores a handoff tied to current files, HEAD and review ticket. It supplies no authorization. Reconcile actual changes first. Current delivery notes guide completed runs. Outstanding checks and reviews take priority.
- RS summary shows actual executions, reuse, nonzero or blocked checks, retry diagnoses and phase counts. RS report --brief returns a compact verdict. Full report and history remain available for investigation. Implementation seconds represent dispatch to finish per task and may overlap. Planning counts run starts, review and evaluation count submissions, delivery counts checkpoints. Check durations measure command execution. Missing timings are unknown.
- RS usage planning --seconds 25 records measured external time. RS usage review --tokens 1200 is an example for a real host-reported increment only. Record each increment once. Values accumulate separately from measured seconds. No token counts are inferred from time or text. A missing count means unavailable.

## Choose expertise from the change

Identify one user outcome, an observable failure and the narrowest meaningful verification. Use [playbooks](playbooks.md) for domain details. Trace API authorization and compatibility, data ownership and recovery, UI interaction and accessibility, streaming interruption and ordering, AI holdout quality and uncertainty, or infrastructure rollback as relevant. Cross-domain work needs a check at the shared boundary. Prefer one coordinator for coupled changes. Stop extra investigations after the evidence resolves the question. Preserve independent acceptance for substantial tracked work.
