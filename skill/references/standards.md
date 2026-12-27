# Engineering and design review

Apply the sections that change the outcome. Keep the depth proportional to risk. A local typo does not require a project plan. For a tracked run, use the controller and the relevant profiles.

## Plan before committing to an approach

1. Trace one real input to its output. Identify the owner of each state transition, public contracts, existing user edits, previous decisions and the smallest reproducible case. Separate observed facts, user constraints, preferences, assumptions and unknowns. Never invent a source, benchmark or test result.
2. Write a short success contract with acceptance IDs. Give each a positive example, a negative or boundary case, a measurable observation and a check. Define non-goals and rollback. For persisted data specify invariants under retry, cancellation, partial failure, concurrency and upgrades.
3. Compare the smallest safe approach and a credible alternative on correctness, reversibility, complexity, runtime cost and fit with the existing code. Explain the strongest reason against your choice. Prototype only questions that evidence can settle cheaply. Respect explicit choices. Keep labels neutral when asking for an independent comparison.
4. Order work by risk and dependency. Give shared interfaces one owner. Keep unfinished integrations visible. Build a thin working path end to end before adding secondary flows. Replan openly if acceptance criteria change.

## Code and refinement

- Read nearby code before choosing patterns. Prefer the project's tested primitives and public APIs. Keep types precise and invariants close to data. Validate untrusted inputs at boundaries. Use consistent error semantics. Avoid silent catches, unbounded retries and permissive fallback behavior.
- Give each resource an owner and a cleanup path. Bound waits and queues. Consider stale responses, duplicate events, authorization per resource, privacy, rollback and transaction boundaries. Base optimization on measurements.
- Keep patches scoped. Review newly introduced dependencies, migrations, lockfiles, generated output, observability and compatibility. Never hide lint or test errors by disabling checks. Use an isolated environment when a check can change shared state.
- Read the complete integrated diff from the caller's perspective. Remove one-off abstractions, dead flags and redundant state when safe. Document decisions or subtle invariants that code cannot express clearly. A justified no-change result is better than cosmetic churn.
- Ask what change to the implementation would cause the test to fail. Try that counterexample on a disposable copy when appropriate. Inspect deleted or weakened assertions, skipped paths and swallowed errors. Verify relevant build, lint, type, unit, integration and end-to-end commands. Treat a missing environment as an explicit gap.
- Reopen affected work before edits, then rerun the relevant suite. Do not submit the refinement record until the integrated version passes. For each finding record the observable issue, intervention and resulting evidence. Explain unresolved limitations separately.

## Original UI and interaction design

Respect existing design systems, established interaction patterns, and accessibility. For a new visual direction, start with the actual audience, content, primary action, density and device. Use the existing frontend-harness when available. If permitted and relevant, research real references such as recent.design, Mobbin, Refero or primary product sites. Record only pages actually seen, what each teaches and what to avoid. Disclose unavailable research. Do not copy distinctive layouts, branding or assets.

1. Develop at least two genuinely different structural options, such as an inline editing workspace versus a guided sequence. A different color palette alone is insufficient. Compare the options on task effort, information hierarchy, discoverability, brand fit and small screens. Choose a direction and explain one specific product detail that makes it distinctive.
2. Define content hierarchy, spacing, type, contrast, focus, imagery and motion purpose. Use realistic data and long labels. Avoid automatically adding hero cards, generic badges, gradients and filler copy. Every visible control needs a working behavior. Respect reduced motion.
3. Exercise a complete primary journey and at least one failure or recovery path. Check touch and keyboard navigation, focus, contrast, zoom, loading, empty, error, disabled, slow-network and long-content states where applicable. Test narrow, intermediate and wide viewports. Check overflow and clipping. Prefer existing accessibility tooling and human inspection together.
4. Capture the real running result. Inspect mobile and desktop screenshots visually. Identify the highest-impact defect, refine, compare the same viewports and rerun interactions. If no defect is supported, record the comparison without inventing a fix. A screenshot checksum cannot judge aesthetics, accessibility or originality.
5. Give the evaluator the task and rendered evidence without the author's choice rationale. Ask them to find an obstacle to the user's goal and identify generic or derivative details. Resolve disagreements through observation. Preserve objective acceptance tests even when the visual result is attractive.

## Evidence and stopping rules

Use a separate reviewer for correctness and a product evaluator for actual outcomes. Do not give the evaluator the first verdict. Prefer traceable examples over arbitrary confidence scores. A reviewer may reject a technically green build. Reproduce concerns, fix material issues and rerun. Never reroll a failed judgment just to obtain approval. Stop when mandatory evidence is present, refinements are verified and no material defects remain, or report a blocker within the task budget.
