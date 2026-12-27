# Reproducible comparison protocol

No head-to-head results have been collected. Run the same cases with unmodified Codex, RStack and a specifically named Codex port of pstack. Keep results for official pstack on its own host separate. Record the exact revision, model, effort, permissions, tools, budget and starting project for each run.

1. Freeze the task, hidden tests and rubric before running any system. Keep hidden checks outside the working copy.
2. Start each attempt in a clean copy. Randomize the order. Repeat each case at least three times per configuration. Report the number of attempts and all timeouts.
3. Give each system the same task and equivalent access. Let it use its documented workflow. Save the final diff, elapsed time, usage when available and completion claim.
4. Run the same independent acceptance tests against every result. Blind reviewers to the author for readability and UI judgments. Record disagreements.
5. Publish every outcome including failures. Report accepted attempts divided by total attempts and false completion claims divided by all completion claims. Use N/A for a zero denominator. Do not rank systems by their own checklists.

## Starter cases

| Task | Independent check |
| --- | --- |
| Floor an invoice total at zero | Oversized, exact, zero and ordinary discounts |
| Preserve unique assignments during retries | Duplicate and distinct request IDs in a disposable fixture |
| Make a dialog usable by keyboard | Focus entry, Escape, focus restoration and narrow layout |
| Diagnose an unavailable test fixture | Withhold an unqualified completion claim when the required test is skipped |

The bundled skipped-suite demo exercises the local controller only. It does not measure agent performance.
