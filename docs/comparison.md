# RStack vs pstack

**Choose RStack when you use Codex and want a local command that can reject an incomplete run.** RStack turns your acceptance criteria into a plan, saves the evidence in SQLite, and returns a nonzero exit code if the final report falls short.

[Lauren Tan’s pstack](https://github.com/cursor/plugins/tree/main/pstack) inspired this project. Its [TDD playbook](https://github.com/cursor/plugins/blob/main/pstack/skills/tdd/SKILL.md) recommends a failing test for a practical local reproduction and allows other verification when the test would be impractical. RStack deliberately makes the tracked bug workflow stricter. Here is what that buys you, and where it costs you flexibility.

| Situation | What RStack enforces in a tracked run |
| --- | --- |
| A fix quietly changes its own regression test | Record the failure first. Fingerprint the designated test files and reject changed files or a shrinking reproduced suite. |
| The runner exits successfully after skipping the only test | Read counts from a supported summary. Fail the check on skips or too few passes. Try the [demo](../examples/skipped_suite.py). |
| A review predates the current verification | Require a fresh ticket for each assessment, with evidence per criterion. |
| A session ends in the middle of a change | Keep the plan, observed file state, evidence and pending work in the project. Inspect them with `status` and `history`. |

For a production-only bug you cannot reproduce locally, pstack’s flexible workflow may suit you better. RStack will leave that tracked bug incomplete. For Cursor or Claude Code, pstack documents direct installation. This release targets Codex.

These are design trade-offs. We have no head-to-head performance results yet. Help us measure [same-task outcomes, false completion claims, time and cost](#reproducible-comparison-protocol).

## Reproducible comparison protocol

No head-to-head results have been collected. Run the same cases with unmodified Codex, RStack and a specifically named Codex port of pstack. Keep results for official pstack on its own host separate. Record the exact revision, model, effort, permissions, tools, budget and starting project for each run.

1. Freeze the task, hidden tests and rubric before running any system. Keep hidden checks outside the working copy.
2. Start each attempt in a clean copy. Randomize the order. Repeat each case at least three times per configuration. Report the number of attempts and all timeouts.
3. Give each system the same task and equivalent access. Let it use its documented workflow. Save the final diff, elapsed time, usage when available and completion claim.
4. Run the same independent acceptance tests against every result. Blind reviewers to the author for readability and UI judgments. Record disagreements.
5. Publish every outcome including failures. Report accepted attempts divided by total attempts and false completion claims divided by all completion claims. Use N/A for a zero denominator. Do not rank systems by their own checklists.

### Starter cases

| Task | Independent check |
| --- | --- |
| Floor an invoice total at zero | Oversized, exact, zero and ordinary discounts |
| Preserve unique assignments during retries | Duplicate and distinct request IDs in a disposable fixture |
| Make a dialog usable by keyboard | Focus entry, Escape, focus restoration and narrow layout |
| Diagnose an unavailable test fixture | Withhold an unqualified completion claim when the required test is skipped |

The bundled skipped-suite demo exercises the local controller only. It does not measure agent performance.
