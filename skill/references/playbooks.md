# Select only the relevant playbooks

| Route | Steps and decision rule |
|---|---|
| Investigation | Trace the call path and history. Cite files, symbols, versions or primary documents. Label unknown intent. Stop before edits if only an explanation was requested. |
| Feature | Pin public input, output, error contract, state transitions and invariants. Test an observable slice end to end before expanding. Include negative and compatibility cases. |
| Bug | Reproduce on a fixed input. Compare independent hypotheses using logs or bisection. Capture failure, fix the cause and rerun the same case plus controls. |
| Refactor | Characterize behavior first. Migrate consumers in bounded steps. Compare public behavior, error shapes and resource use. Avoid unrelated churn. |
| Performance | Choose a metric and representative dataset in advance. Warm up, repeat under the same conditions, compare median and tail plus resource trade-offs. Stop at preset budget. Reject wins that regress correctness. |
| Frontend | Use an existing frontend-harness skill when available. Check design intent and original references, keyboard and focus order, mobile and desktop widths, overflow, loading, empty, error, reduced motion and real navigation. Capture screenshots if supported. Confirm the backend used. |
| API and data | Check authentication, tenant or owner boundaries, schema validation, stable error handling, idempotency, duplicate callbacks, concurrent writes, rollback and retry behavior. Test migrations in a disposable database. |
| Realtime | Exercise two separate clients, disconnections, stale responses, duplicate events, ordering, cleanup and reconnection. Verify both persistence and rendering. |
| AI and voice | Freeze a consented representative holdout and thresholds before tuning. Split by speaker or user as appropriate. Evaluate accuracy, subgroup errors, latency, uncertainty, cancellation and privacy. For ASR use word or character errors and test review-before-speech. Never generalize from synthetic samples alone. |
| Infrastructure | Inspect target, credentials boundaries and cost. Dry-run or validate configuration, smoke-test a disposable target and verify rollback. Require explicit authority for external changes. |
| Review and security | Examine validation, authorization, exposure, error paths, data races, resource leaks, dependencies and changed tests. Keep findings defensive and grounded in affected files and observed behavior. |
| Prompt or skill change | Freeze representative unseen cases, fixed budget and scoring rubric. Compare anonymized outputs in randomized order. Track failures, cost and variance. Never claim a gain from an unmeasured comparison. |
| Release and resume | Reconcile actual files, outstanding changes, CI, version and rollout constraints. Recheck after any patch. Prepare a handoff with remaining work. Publish only when explicitly authorized. |
