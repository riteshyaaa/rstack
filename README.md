# RStack for Codex

Give Codex a task. RStack helps it plan the work, coordinate agents, and show which tests actually passed. If the only test was skipped, RStack keeps the task open.

## Install

Run this once in **Windows PowerShell**, **macOS Terminal**, or a **Linux terminal**.

```sh
npx --yes github:riteshyaaa/rstack
```

Requires Codex, Git, Python 3.11+ and Node.js with npx. [Install without Node.js](docs/setup.md#install-without-nodejs)

Once you see **install OK**, open a new Codex chat in your Git project.

## Try it

```text
$rstack Fix the checkout bug where a coupon can make the total negative.
Reproduce it first, then verify the fix and show me the test results.
```

## Why use RStack?

- **Protect regression tests.** A tracked bug fix must pass the same test that exposed the bug.
- **Catch misleading results.** A successful exit code alone cannot pass a tracked test check.
- **Resume interrupted work.** Plans, checks, and review decisions stay in your project under `.rstack/`.

Compared with [pstack](https://github.com/cursor/plugins/tree/main/pstack), RStack is a stricter fit for reproducible bugs in Codex. Its local checks can block completion when evidence is missing. [See the comparison and trade-offs](docs/comparison.md).

[Setup and removal](docs/setup.md) · [Agent roles](skill/references/delegation.md) · [Contribute](CONTRIBUTING.md) · [MIT license](LICENSE)
