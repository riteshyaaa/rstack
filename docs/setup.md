# Setup and removal

[Quick install](../README.md#install) works for all your projects. To upgrade from 2.0 to 2.1, run the quick install again and open a new Codex chat. The installer recognizes unchanged 2.0 files and stops if it finds local edits.

## Manage your installation

The [quick install](../README.md#install) downloads the installer from GitHub with npx. It chooses a compatible Python interpreter and verifies the installed files. Run it again to check for missing files and restore them.

| Action | Command |
| --- | --- |
| Verify | `npx --yes github:riteshyaaa/rstack check` |
| Remove | `npx --yes github:riteshyaaa/rstack uninstall` |
| Install in the current project only | `npx --yes github:riteshyaaa/rstack --project .` |

If PowerShell blocks `npx.ps1`, use `npx.cmd` in place of `npx`. No policy change is needed.

## Install without Node.js

[Download the ZIP](https://github.com/riteshyaaa/rstack/archive/refs/heads/main.zip) and extract it. You still need Codex, Git and Python 3.11+.

- **Windows** — double-click **install.cmd** in the extracted folder.
- **macOS and Linux** — open the extracted folder in Terminal and run `python3 install.py install`.

## Manage a downloaded copy

Open a terminal in the folder containing `install.py`. Run only the command for your platform.

| Action | Windows | macOS or Linux |
| --- | --- | --- |
| Install and verify | `py -3 install.py install` | `python3 install.py install` |
| Check an existing install | `py -3 install.py check` | `python3 install.py check` |
| Remove RStack | `py -3 install.py uninstall` | `python3 install.py uninstall` |

If your system uses `python` for Python 3.11 or newer, use it in place of `py -3` or `python3`.

The installer puts the skill in `~/.agents/skills/rstack` and eight role profiles in `~/.codex/agents`. It checks installed files against the source and refuses to overwrite unrecognized changes. Uninstall leaves your project history intact.

For a single project, append `--project "/path/to/project"` to each command. Use the same project path when checking or removing it. The Windows double-click installer always uses your home folder.

## Troubleshooting

- **Folder already exists** — open the existing RStack folder and use the commands above. Avoid cloning into your app.
- **Python or Git missing** — install [Python](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads), then reopen the terminal. If Windows selects an older Python, try `py -3.13 install.py install` with Python 3.13 installed.
- **Incomplete source** — extract the entire ZIP before launching the installer. Keep the skill and agent folders beside the script.
- **File differs** — back up your edits and compare the file named in the message with the version in the download before replacing anything.
- **Codex cannot find RStack** — run the check command as the same user who runs Codex. Start a new session in a Git project and type `$rstack` in chat.

## Test the controller without installing

Run `python3 examples/skipped_suite.py` on macOS or Linux, or `py -3 examples/skipped_suite.py` on Windows. The demo deliberately skips a test. Expect RStack to reject that run and print “Demo passed.”

Codex coordinates the agents. The Python controller stores evidence locally in SQLite. It cannot authenticate reviewer identities or judge usability from a screenshot. Run trusted project commands only. See [controller commands](../skill/references/controller.md) and [security](../SECURITY.md).
