# RStack · Evidence-based orchestration for Codex

[Quick start](#install) · [RStack vs pstack](#when-is-rstack-a-better-fit-than-pstack) · [Try the demo](examples/skipped_suite.py) · [Contribute](CONTRIBUTING.md) · [MIT license](LICENSE)

**Your test command exited successfully. Did it actually test anything?**

RStack gives Codex a local record of what changed, which checks ran, and why a task passed or stayed open. Try a deliberately skipped test in a disposable project. No model access or installation required.

```sh
git clone https://github.com/riteshyaaa/rstack.git
cd rstack
python examples/skipped_suite.py
```

```text
Runner exit 0 | 0 passed | 1 skipped | RStack FAILED
Demo passed. RStack rejected the skipped suite.
```

## Install

Use Python 3.11 or newer, Git and a Codex environment that supports skills. Download the source or clone this repository. From the project root, run the following commands in order. On Windows you can substitute `py -3.13` for `python`.

```sh
python install.py selftest
python install.py install
python install.py check
```

The installer writes the skill to `~/.agents/skills/rstack` and eight role profiles to `~/.codex/agents`. Inspect paths with `python install.py list`. Add `--project PATH` to install, check and uninstall for a single project. Use `python install.py uninstall` to remove unchanged files.

## Try a tracked task

Open a fresh Codex session in a Git project. Give it a requirement with a result you can check.

> $rstack Run a tracked bug fix. A coupon larger than the invoice total produces a negative amount. Reproduce the failure, preserve ordinary discounts, and verify the fix with the same test. Report any missing evidence. Do not publish changes.

Codex coordinates the work. The local Python controller records the task graph, test outcomes and review decisions in an ignored SQLite database under `.rstack/`. It never launches models itself.

| Question | What a tracked run records or checks |
| --- | --- |
| Did a fix weaken the regression test? | Fingerprints of designated regression files before and after the change |
| Did enough tests pass? | Reported pass counts, skips, failures and a baseline when available |
| What changed after review? | Working files visible to Git and designated UI screenshots |
| Who checked the result? | Distinct reported reviewer and evaluator identities with evidence for each criterion |

## When is RStack a better fit than pstack?

**Choose RStack when you use Codex and want a local command that can reject an incomplete run.** RStack turns your acceptance criteria into a plan, saves the evidence in SQLite, and returns a nonzero exit code if the final report falls short.

[Lauren Tan’s pstack](https://github.com/cursor/plugins/tree/main/pstack) inspired this project. Its [TDD playbook](https://github.com/cursor/plugins/blob/main/pstack/skills/tdd/SKILL.md) recommends a failing test for a practical local reproduction and allows other verification when the test would be impractical. RStack deliberately makes the tracked bug workflow stricter. Here is what that buys you, and where it costs you flexibility.

| Situation | What RStack enforces in a tracked run |
| --- | --- |
| A fix quietly changes its own regression test | Record the failure first. Fingerprint the designated test files and reject changed files or a shrinking reproduced suite. |
| The runner exits successfully after skipping the only test | Read counts from a supported summary. Fail the check on skips or too few passes. Try the [demo](examples/skipped_suite.py). |
| A review predates the current verification | Require a fresh ticket for each assessment, with evidence per criterion. |
| A session ends in the middle of a change | Keep the plan, observed file state, evidence and pending work in the project. Inspect them with `status` and `history`. |

For a production-only bug you cannot reproduce locally, pstack’s flexible workflow may suit you better. RStack will leave that tracked bug incomplete. For Cursor or Claude Code, pstack documents direct installation. This release targets Codex.

These are design trade-offs. We have no head-to-head performance results yet. Help us measure [same-task outcomes, false completion claims, time and cost](docs/comparison.md).

## Help improve RStack

Try the skipped-suite demo, then bring a case that fooled an agent. A small failing example, the expected verdict and a sanitized test summary are especially useful. Contributions to test-runner support, Windows compatibility and reproducible comparisons are welcome. See [how to contribute](CONTRIBUTING.md).

## Limits

Strict checks can reject legitimate skips. Supported formats include Python unittest, English pytest summaries, Node TAP and a project adapter. Reported counts and identities still require trustworthy inputs. A screenshot fingerprint cannot establish usability. Agents share the permissions of their environment. Run trusted commands in isolated projects and keep private data out of plans and logs.

[Controller commands](skill/references/controller.md) · [Design standards](skill/references/standards.md) · [Agent roles](skill/references/delegation.md) · [Contributing](CONTRIBUTING.md)
