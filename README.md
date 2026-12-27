# RStack for Codex

Give Codex a task. RStack helps it plan the work, coordinate agents, and show which tests actually passed. If the only test was skipped, RStack keeps the task open.

## Install

You need **Codex**, **Git**, and **Python 3.11+**. No extra Python packages are required.

**Windows** — [Download the ZIP](https://github.com/riteshyaaa/rstack/archive/refs/heads/main.zip), extract it, and double-click **install.cmd** inside the extracted folder.

**macOS or Linux** — run this in Terminal.

```sh
git clone https://github.com/riteshyaaa/rstack.git && python3 rstack/install.py install
```

<details>
<summary>Prefer PowerShell on Windows?</summary>

```powershell
cmd /c "git clone https://github.com/riteshyaaa/rstack.git && py -3 rstack\install.py install"
```

</details>

When you see **install OK**, the installer has verified the files. You only need to install once per user.

## Try it

Start a **new Codex chat** in your Git project. Paste this into the chat, then replace the example with your own task.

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
