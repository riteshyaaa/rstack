# RStack for Codex

**An open-source engineering orchestrator that turns a requirement into an implemented, reviewed, and verified change.**

RStack gives Codex a structured way to plan, design, implement, test, refine, and deliver software. It combines one installable skill, eight specialized agent roles, domain-specific engineering playbooks, and a local Python controller that records evidence and checks whether tracked work is complete.

[Install](#install) · [What's new](#whats-new-in-21) · [Capabilities](#engineering-capabilities) · [Agent roles](#eight-specialized-agent-roles) · [Documentation](#documentation)

## Install

Run the same command in **Windows PowerShell, macOS Terminal, or a Linux terminal**.

```sh
npx --yes github:riteshyaaa/rstack
```

Requires Codex, Git, Python 3.11+, and Node.js with npx. [Install without Node.js](docs/setup.md#install-without-nodejs).

Already using RStack 2.0? Run the same command to upgrade to 2.1. The installer preserves unrecognized local edits by stopping on conflicts.

## Use RStack

After **install OK**, open a new Codex chat in a Git project and invoke the skill with your requirement.

```text
$rstack Fix the checkout bug where a coupon can make the total negative.
Reproduce it first, then verify the fix and show me the test results.
```

You can also ask RStack to build a feature, redesign a dashboard, investigate a slow API, review a migration, or evaluate an AI integration. The coordinator selects the relevant workflow and adjusts the amount of work to the task.

## What's new in 2.1

| Feature | New behavior |
| --- | --- |
| **Intelligent verification** | `verify --affected` reruns affected checks and reuses eligible passing results within the same tracked run. Changes to declared inputs, shared dependencies, environment, runtime, or the frozen check contract invalidate matching evidence. |
| **Token efficiency** | Compact output by default, targeted diagnostics, and `report --brief` reduce repeated context and unnecessary log output. Host-reported token usage can be recorded when available. |
| **Adaptive orchestration** | Starts with one coordinator and a default limit of one worker slot. Adds workers only when independent tasks benefit from parallel execution, with a maximum of four workers or the host's lower limit. |
| **Smart resume** | `resume` and `checkpoint` preserve progress, completed tasks, verified state, blockers, and the next action. The coordinator reconciles actual files before continuing. |
| **Performance reporting** | `summary` records check durations, executed and reused checks, nonzero or blocked results, retries, phase activity, and the last verified snapshot. |
| **Engineering judgment** | Routes work to the relevant engineering guidance and chooses the smallest meaningful checks, with independent acceptance review for substantial tracked changes. |

Verification reuse is opt-in for deterministic checks with declared dependencies. Live integrations, browser checks, reproduced failures, and uncertain or sensitive checks need fresh evidence. See the [2.1 operating guide](skill/references/efficiency.md).

## Engineering capabilities

RStack selects from the following playbooks instead of running every process for every request. The guidance covers work from initial investigation to delivery.

| Area | What RStack guides Codex to do |
| --- | --- |
| **Requirements and planning** | Define scope, acceptance criteria, constraints, edge cases, dependencies, and measurable success before substantial implementation. |
| **System design and architecture** | Trace data flow, compare viable designs, define interfaces and invariants, and evaluate complexity, compatibility, cost, and reversibility. |
| **Feature development** | Implement working features in dependency order, connect the actual components, and exercise positive, negative, and boundary cases. |
| **UI/UX design and redesign** | Compare distinct visual directions, refine information hierarchy, respect design systems, and inspect responsive layouts and real user journeys. |
| **Accessibility** | Review keyboard navigation, focus, contrast, zoom, reduced motion, overflow, and interaction states. |
| **Backend and API engineering** | Validate inputs, check authentication and per-resource authorization, preserve API contracts, and verify integrations and error handling. |
| **Database and data engineering** | Review schemas, migrations, transactions, concurrent writes, ownership, idempotency, duplicate prevention, and rollback. |
| **Real-time systems** | Evaluate reconnects, disconnects, ordering, duplicate events, stale responses, persistence, and resource cleanup. |
| **AI and voice engineering** | Evaluate representative holdouts, accuracy, latency, uncertainty, subgroup performance, cancellation, and privacy. |
| **Performance and scalability** | Measure representative workloads, compare latency and resource usage, identify bottlenecks, and evaluate optimization trade-offs. |
| **Reliability and resilience** | Check bounded waits and queues, retry behavior, partial failure, concurrency, recovery, and cleanup. |
| **Security and privacy** | Examine authorization boundaries, untrusted inputs, dependency risks, sensitive data exposure, and unsafe error paths. |
| **Infrastructure and DevOps** | Review configuration and target environments, validate changes, run smoke tests, consider costs, and verify rollback. |
| **Debugging and refactoring** | Reproduce failures, investigate competing hypotheses, fix root causes, preserve behavior, and remove unnecessary complexity. |
| **Prompt and skill evaluation** | Define unseen evaluation cases, compare outcomes against a fixed rubric, and record failures, cost, and variance. |
| **Release and handoff** | Reconcile outstanding changes, CI results, version and rollout constraints, and verify authorized delivery. |

These are engineering workflows, selected according to the task. RStack does not bundle every external scanner, load tester, browser, model, or deployment service. It uses the available project and host tools.

## How RStack works

```mermaid
flowchart TD
    A[User requirement] --> B[Coordinator: scope and plan]
    B --> C{Independent work?}
    C -->|Yes| D[Scoped agent tasks]
    C -->|No| E[Coordinator implementation]
    D --> F[Integrate and verify]
    E --> F
    F --> G[Refine, review and evaluate]
    G --> H{Acceptance criteria satisfied?}
    H -->|No| I[Diagnose and repair]
    I --> F
    H -->|Yes| J[Report and record verified lessons]
```

For small changes, the coordinator uses a lightweight workflow. For substantial tracked work, the controller records the plan, task dependencies, checks, reviews, refinements, and completion verdict in a local SQLite database under `.rstack/`.

### Evidence-based quality checks

- **Frozen acceptance criteria** — every tracked criterion needs a task and an executable check. Lint, build, or exit-only checks cannot supply behavioral evidence on their own.
- **Test-driven bug fixes** — record a failing reproduction before the fix, fingerprint protected regression files, and require the same case to pass without weakening the tests.
- **Test integrity** — supported test-result parsers reject skips, zero passing tests, insufficient pass counts, and inconsistent summaries.
- **Scoped execution** — dependency-aware task dispatch, overlapping path checks, bounded retries, and working-tree drift detection help the coordinator manage changes.
- **UI refinement** — the UI profile requires current mobile and desktop screenshot evidence alongside documented design and interaction review.
- **Fresh review and evaluation** — require a refinement record and separate assessments with current tickets and evidence for each criterion. If independent participants are unavailable, record that limitation.
- **Verified completion and recovery** — incomplete tracked work returns a nonzero report result. Inspect failures, resume unfinished work, and retain evidence-backed project lessons.

See [controller workflow and quality profiles](skill/references/controller.md) and [engineering standards](skill/references/standards.md).

## Eight specialized agent roles

| Role | Responsibility |
| --- | --- |
| Explorer | Investigates existing code, contracts, history, tests, and risks. |
| Architect | Compares design alternatives and defines interfaces, invariants, and trade-offs. |
| Designer | Develops distinct UI directions and reviews visual and interaction quality. |
| Worker | Implements a scoped task and runs focused checks. |
| Verifier | Tests actual behavior against acceptance criteria and reports missing evidence. |
| Reviewer | Examines implementation quality, regressions, security, and test integrity. |
| Evaluator | Independently assesses the delivered outcome against the original requirements. |
| Critic | Challenges assumptions and searches for counterexamples and weak tests. |

Codex coordinates these roles through its native agent capabilities when available. RStack's controller tracks work and evidence locally. It does not launch models itself or guarantee independent judgment.

[Agent delegation guide](skill/references/delegation.md)

## Manage your installation

```sh
# Verify installation
npx --yes github:riteshyaaa/rstack check

# Install only in the current project
npx --yes github:riteshyaaa/rstack --project .

# Uninstall
npx --yes github:riteshyaaa/rstack uninstall
```

Use the same project path when checking or removing a project-local installation. [Setup, upgrade, and troubleshooting](docs/setup.md).

## Why RStack?

Inspired by [pstack](https://github.com/cursor/plugins/tree/main/pstack), RStack focuses on Codex and adds local enforcement for tracked bug reproduction, test integrity, evidence freshness, resumable progress, and completion reporting.

For a reproducible bug, these checks help detect incomplete fixes and misleading test results. RStack also aims to limit repetitive work through its 2.1 verification and reporting improvements. See the [comparison, trade-offs, and evaluation protocol](docs/comparison.md).

No head-to-head benchmark has established overall superiority or a percentage reduction in tokens, time, or defects. The controller provides evidence checks within its documented trust boundaries, so test quality, actual agent independence, security, and production readiness still require engineering judgment.

## Documentation

| Guide | Contents |
| --- | --- |
| [Setup](docs/setup.md) | Installation, upgrade, check, removal, and troubleshooting |
| [Operating guide](skill/references/efficiency.md) | Affected checks, compact output, checkpoints, and performance reporting |
| [Engineering playbooks](skill/references/playbooks.md) | Task-specific workflows |
| [Engineering standards](skill/references/standards.md) | Architecture, code quality, original UI design, and refinement |
| [Controller reference](skill/references/controller.md) | Commands, quality profiles, state, and evidence |
| [Agent delegation](skill/references/delegation.md) | Role responsibilities and coordination |
| [Comparison](docs/comparison.md) | pstack comparison and reproducible evaluation protocol |
| [Security](SECURITY.md) | Trust boundaries and safe use |

## Contribute

Found a bug, a false completion claim, or a way to make agent workflows more efficient? Contributions and reproducible evaluations are welcome.

[Contribution guidelines](CONTRIBUTING.md) · [MIT license](LICENSE)
